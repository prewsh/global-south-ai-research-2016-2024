"""Local OpenAlex caching and an authenticated free-budget guard."""

import csv
import fcntl
import gzip
import hashlib
import json
import os
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://api.openalex.org"
CACHE = ROOT / "data/raw/openalex"
REPORTS = ROOT / "outputs/reports"
CONFIG = yaml.safe_load((ROOT / "config/research_config.yaml").read_text())
RESERVE = Decimal(CONFIG["openalex"]["daily_reserve_usd"])
PAGE_SIZE = CONFIG["openalex"]["page_size"]
WORK_FIELDS = (
    "id", "doi", "display_name", "publication_year", "publication_date", "type",
    "authorships", "topics", "primary_topic", "is_authors_truncated",
    "countries_distinct_count",
)


class OpenAlexError(RuntimeError):
    """An error message safe to display without exposing credentials."""


@contextmanager
def exclusive_run():
    CACHE.mkdir(parents=True, exist_ok=True)
    with (CACHE / "collector.lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise OpenAlexError("Another local OpenAlex run is already active.") from error
        yield


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def works_cache_path(params, *, authenticated, work_id=None):
    scope = "authenticated" if authenticated else "anonymous-scout"
    path = f"/works/{work_id}" if work_id else "/works"
    identity = json.dumps([scope, path, params], sort_keys=True)
    return CACHE / scope / f"{hashlib.sha256(identity.encode()).hexdigest()}.json.gz"


def read_works_cache(params, *, authenticated, work_id=None):
    path = works_cache_path(params, authenticated=authenticated, work_id=work_id)
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    return None


class OpenAlex:
    def __init__(self, anonymous=False):
        load_dotenv(ROOT / ".env")
        self.key = "" if anonymous else os.getenv("OPENALEX_API_KEY", "").strip()
        if not (anonymous or self.key):
            raise OpenAlexError("Add OPENALEX_API_KEY to the local .env file.")
        self.minimum_interval = 1 / CONFIG["openalex"]["requests_per_second"]
        self.last_request = 0.0

        headers = {"Accept": "application/json", "User-Agent": "global-south-ai-research/0.1"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        self.http = httpx.Client(
            base_url=BASE_URL, headers=headers, timeout=35.0, follow_redirects=False
        )

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.http.close()

    def request(self, path, params=None, *, before_attempt=None):
        for attempt in range(4):
            if before_attempt:
                before_attempt()
            time.sleep(max(0, self.minimum_interval - (time.monotonic() - self.last_request)))
            self.last_request = time.monotonic()
            delay = 2 ** attempt
            try:
                response = self.http.get(path, params=params)
            except httpx.RequestError:
                response = None
            if response is not None:
                if response.is_success:
                    try:
                        return response.json()
                    except ValueError:
                        pass
                else:
                    delay = self.retry_delay(path, response, delay)
            if attempt < 3:
                time.sleep(delay)
        raise OpenAlexError(f"OpenAlex did not return a usable response on {path}.")

    @staticmethod
    def retry_delay(path, response, delay):
        status = response.status_code
        if status not in {429, 500, 502, 503, 504}:
            raise OpenAlexError(f"OpenAlex returned HTTP {status} on {path}.")
        if status == 429:
            try:
                reason = response.json().get("reason")
            except (ValueError, AttributeError):
                reason = None
            if reason == "daily_budget":
                raise OpenAlexError("OpenAlex daily allowance reached. Retry after the reset.")
        retry_after = response.headers.get("Retry-After", "")
        delay = max(delay, int(retry_after) if retry_after.isdigit() else 0)
        if delay > 60:
            raise OpenAlexError(f"OpenAlex asked for a {delay}s pause. Rerun after that pause.")
        return delay

    def allowance(self):
        if not self.key:
            raise OpenAlexError("OpenAlex requires a key to check the account allowance.")
        # The response can echo the API key. Only these documented fields leave this method.
        try:
            rate = self.request("/rate-limit")["rate_limit"]
            allowance = {
                name: rate[name] for name in (
                    "daily_budget_usd", "daily_used_usd", "daily_remaining_usd",
                    "prepaid_balance_usd", "resets_at", "per_second_limits", "endpoint_costs_usd",
                )
            }
            budget = Decimal(str(allowance["daily_budget_usd"]))
            prepaid = Decimal(str(allowance["prepaid_balance_usd"]))
            rates = allowance["endpoint_costs_usd"]
            list_cost = Decimal(str(rates["list"]))
            singleton_cost = Decimal(str(rates["singleton"]))
            remaining = Decimal(str(allowance["daily_remaining_usd"]))
            valid = (
                Decimal("0") < budget <= Decimal("1")
                and prepaid == 0
                and Decimal("0") < list_cost <= budget
                and Decimal("0") <= singleton_cost <= budget
                and Decimal("0") <= remaining <= budget
            )
        except (KeyError, TypeError, ArithmeticError):
            valid = False
        if not valid:
            raise OpenAlexError("The API did not confirm a free allowance with zero prepaid balance.")
        return allowance, list_cost

    def require_free_capacity(self, singleton):
        allowance, list_cost = self.allowance()
        expected_cost = (
            Decimal(str(allowance["endpoint_costs_usd"]["singleton"])) if singleton else list_cost
        )
        if not expected_cost.is_finite() or expected_cost < 0:
            raise OpenAlexError("OpenAlex returned an invalid cost estimate.")
        if Decimal(str(allowance["daily_remaining_usd"])) - expected_cost < RESERVE:
            raise OpenAlexError(
                f"Stopping at the free allowance reserve. Reset: {allowance['resets_at']}."
            )

    def works(self, params, *, work_id=None):
        path = f"/works/{work_id}" if work_id else "/works"
        cache_args = {"authenticated": bool(self.key), "work_id": work_id}
        cached = read_works_cache(params, **cache_args)
        if cached is not None:
            return cached
        cache_path = works_cache_path(params, **cache_args)
        guard = (lambda: self.require_free_capacity(bool(work_id))) if self.key else None
        started = time.monotonic()
        response = self.request(path, params, before_attempt=guard)
        entry = {
            "request_elapsed_seconds": round(time.monotonic() - started, 3),
            "retrieved_at_utc": utc_now(),
            "path": path,
            "params": params,
            "authenticated": bool(self.key),
            "response": response,
        }
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = cache_path.with_suffix(".tmp")
        with gzip.open(temporary, "wt", encoding="utf-8") as stream:
            json.dump(entry, stream, separators=(",", ":"), ensure_ascii=False)
        temporary.replace(cache_path)
        return entry


def country_codes():
    with (ROOT / "config/countries.csv").open(newline="") as stream:
        return [row["iso2"] for row in csv.DictReader(stream)]


def collection_years(sensitivity=False):
    if sensitivity:
        year = CONFIG["sensitivity_year"]
        return range(year, year + 1)
    start, end = CONFIG["study_years"]
    return range(start, end + 1)


def work_filter(year_start, year_end, countries=(), ai=None, types=None):
    year = str(year_start) if year_start == year_end else f"{year_start}-{year_end}"
    types = CONFIG["publication_types"] if types is None else types
    parts = [f"publication_year:{year}", f"type:{'|'.join(types)}", "is_retracted:false"]
    if countries:
        parts.append(f"authorships.countries:{'|'.join(countries)}")
    subfields = CONFIG["ai_subfields"]
    artificial_intelligence = subfields["artificial_intelligence"]
    vision = subfields["computer_vision_and_pattern_recognition"]
    ai_filters = {
        "primary": f"topics.subfield.id:{artificial_intelligence}",
        "strict": f"primary_topic.subfield.id:{artificial_intelligence}",
        "expanded": f"topics.subfield.id:{artificial_intelligence}|{vision}",
    }
    if ai:
        parts.append(ai_filters[ai])
    return ",".join(parts)


def year_counts(client, filter_value, years):
    entry = client.works({"filter": filter_value, "group_by": "publication_year", "per_page": 100})
    return unpack_year_counts(entry, years), entry


def unpack_year_counts(entry, years):
    result = entry["response"]
    groups = result["group_by"]
    counts = {int(group["key"]): group["count"] for group in groups}
    if (
        len(counts) != len(groups)
        or counts.keys() - set(years)
        or any(type(count) is not int or count < 0 for count in counts.values())
        or sum(counts.values()) != result["meta"]["count"]
    ):
        raise OpenAlexError("The annual OpenAlex buckets did not match the total result count.")
    return {year: counts.get(year, 0) for year in years}


def work_page_params(year, countries, cursor):
    params = {
        "filter": work_filter(year, year, countries, "expanded"),
        "per_page": PAGE_SIZE,
        "select": ",".join(WORK_FIELDS),
        # "openalex" is the live API's sortable alias for the unique work ID.
        "sort": "openalex:asc",
    }
    if cursor is not None:
        params["cursor"] = cursor
    return params
