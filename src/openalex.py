"""Local OpenAlex caching and an authenticated free-budget guard."""

import fcntl
import gzip
import hashlib
import json
import os
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

import httpx
import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://api.openalex.org"
CACHE = ROOT / "data/raw/openalex"
CONFIG = yaml.safe_load((ROOT / "config/research_config.yaml").read_text())
RESERVE = Decimal(CONFIG["openalex"]["daily_reserve_usd"])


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


def endpoint_cache_path(path, params, *, authenticated):
    scope = "authenticated" if authenticated else "anonymous-scout"
    identity = json.dumps([scope, path, params], sort_keys=True)
    return CACHE / scope / f"{hashlib.sha256(identity.encode()).hexdigest()}.json.gz"


def works_cache_path(params, *, authenticated, work_id=None):
    path = f"/works/{work_id}" if work_id else "/works"
    return endpoint_cache_path(path, params, authenticated=authenticated)


def read_endpoint_cache(path, params, *, authenticated):
    path = endpoint_cache_path(path, params, authenticated=authenticated)
    if path.exists():
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    return None


def read_works_cache(params, *, authenticated, work_id=None):
    path = f"/works/{work_id}" if work_id else "/works"
    return read_endpoint_cache(path, params, authenticated=authenticated)


class OpenAlex:
    def __init__(self, anonymous=False):
        load_dotenv(ROOT / ".env")
        self.key = "" if anonymous else os.getenv("OPENALEX_API_KEY", "").strip()
        if not (anonymous or self.key):
            raise OpenAlexError("Add OPENALEX_API_KEY to the local .env file.")
        self.minimum_interval = 1 / CONFIG["openalex"]["requests_per_second"]
        self.last_request = 0.0

        headers = {"Accept": "application/json", "User-Agent": "global-south-scientific-research/0.1"}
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
        return self._cached_request(path, params, singleton=bool(work_id))

    def sources(self, params):
        return self._cached_request("/sources", params, singleton=False)

    def _cached_request(self, path, params, *, singleton):
        cache_args = {"authenticated": bool(self.key)}
        cached = read_endpoint_cache(path, params, **cache_args)
        if cached is not None:
            return cached
        cache_path = endpoint_cache_path(path, params, **cache_args)
        guard = (lambda: self.require_free_capacity(singleton)) if self.key else None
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
        result["meta"].get("timed_out")
        or len(counts) != len(groups)
        or counts.keys() - set(years)
        or any(type(count) is not int or count < 0 for count in counts.values())
        or sum(counts.values()) != result["meta"]["count"]
    ):
        raise OpenAlexError("The annual OpenAlex buckets did not match the total result count.")
    return {year: counts.get(year, 0) for year in years}


def parse_country_buckets(response):
    groups = response["group_by"]
    buckets = {int(group["key"]): group["count"] for group in groups}
    if (
        response["meta"].get("timed_out")
        or len(buckets) != len(groups)
        or any(k <= 0 or type(value) is not int or value <= 0 for k, value in buckets.items())
        or sum(buckets.values()) != response["meta"]["count"]
    ):
        raise OpenAlexError("The fractional denominator query returned incomplete or invalid country-count buckets.")
    return buckets


def fractional_total(buckets):
    return sum((Fraction(number, k) for k, number in buckets.items()), Fraction(0))
