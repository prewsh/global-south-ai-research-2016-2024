"""Freeze the grouped OpenAlex responses for primary fields, including unknowns."""

import argparse
import json
import time
from decimal import Decimal
from itertools import product

from build_phase6_baseline import BASELINE, COUNTRIES, STUDY, read_csv
from openalex import (
    CONFIG, RESERVE, ROOT, OpenAlex, OpenAlexError, exclusive_run, read_works_cache,
    utc_now, work_filter, write_json,
)

DATA = ROOT / "data/phase7"
FIELD_MANIFEST = DATA / "openalex_field_queries.json"
YEARS = range(BASELINE.start, STUDY.stop)
PAGE_SIZE = CONFIG["openalex"]["page_size"]
FIELD_GROUP = "primary_topic.field.id:include_unknown"


def scopes():
    return [row["iso2"] for row in read_csv(COUNTRIES)] + ["world"]


def country_filter(scope):
    return [] if scope == "world" else [scope]


def field_params(scope, year):
    return {
        "filter": work_filter(year, year, country_filter(scope)),
        "group_by": FIELD_GROUP,
        "per_page": PAGE_SIZE,
    }


def parse_fields(response):
    meta = response["meta"]
    groups = response["group_by"]
    values = {}
    for group in groups:
        prefix = "https://openalex.org/fields/"
        key = group["key"]
        if not key.startswith(prefix):
            raise OpenAlexError(f"Unexpected OpenAlex field identifier: {key}")
        field = key.removeprefix(prefix)
        count = group["count"]
        if field in values or type(count) is not int or count <= 0:
            raise OpenAlexError("Duplicate or invalid field count.")
        values[field] = count
    if (meta.get("timed_out") or meta.get("next_cursor") or len(groups) >= PAGE_SIZE
            or sum(values.values()) != meta["count"]):
        raise OpenAlexError("Primary field counts do not partition the whole eligible corpus.")
    return values


def collect_fields():
    design = list(product(scopes(), YEARS))
    jobs = [(scope, year, field_params(scope, year)) for scope, year in design]
    started = time.monotonic()
    with exclusive_run(), OpenAlex() as client:
        before, unit_cost = client.allowance()
        new_count = sum(read_works_cache(params, authenticated=True) is None for _, _, params in jobs)
        estimate = new_count * unit_cost
        if Decimal(str(before["daily_remaining_usd"])) - estimate < RESERVE:
            raise OpenAlexError("The field plan exceeds the verified free allowance reserve.")
        print(f"Verified allowance. Field preflight: {new_count} uncached requests, up to ${estimate}.",
              flush=True)
        archive = {}
        field_names = {}
        for index, (scope, year, params) in enumerate(jobs, 1):
            entry = client.works(params)
            values = parse_fields(entry["response"])
            archive[f"{scope}:{year}"] = {
                "retrieved_at_utc": entry["retrieved_at_utc"], "count": entry["response"]["meta"]["count"],
                "fields": dict(sorted(values.items())),
            }
            for group in entry["response"]["group_by"]:
                key = group["key"].rsplit("/", 1)[-1]
                old_name = field_names.setdefault(key, group["key_display_name"])
                if old_name != group["key_display_name"]:
                    raise OpenAlexError(f"Conflicting names for field {key}")
            if index % 50 == 0 or index == len(jobs):
                print(f"Checked {index}/{len(jobs)} field queries.", flush=True)
        after, _ = client.allowance()

    return {
        "completed_at_utc": utc_now(), "group_by": FIELD_GROUP, "per_page": PAGE_SIZE,
        "request_filters": "The canonical whole-publication filter is generated per scope and calendar year.",
        "new_successful_requests": new_count, "cache_hits": len(jobs) - new_count,
        "nominal_usage_usd": str(estimate), "cash_spent_usd": 0,
        "elapsed_seconds": round(time.monotonic() - started, 2),
        "budget_before": before, "budget_after": after,
        "field_names": dict(sorted(field_names.items())), "queries": archive,
    }


def load_fields():
    manifest = json.loads(FIELD_MANIFEST.read_text())
    jobs = {f"{scope}:{year}" for scope, year in product(scopes(), YEARS)}
    if set(manifest["queries"]) != jobs or len(manifest["field_names"]) != 27:
        raise ValueError("Missing scopes, years or field catalog entries.")
    if "unknown" not in manifest["field_names"]:
        raise ValueError("Missing unclassified field.")
    for row in manifest["queries"].values():
        if (row["fields"].keys() - manifest["field_names"].keys()
                or any(type(count) is not int or count <= 0 for count in row["fields"].values())
                or row["count"] != sum(row["fields"].values())):
            raise ValueError("Archived field totals failed reconciliation.")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    if parser.parse_args().collect:
        write_json(FIELD_MANIFEST, collect_fields())
    manifest = load_fields()
    print(f"Verified {len(manifest['queries'])} grouped field responses.")


if __name__ == "__main__":
    main()
