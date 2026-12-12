"""Check feasibility and collect grouped OpenAlex counts."""

import argparse
import csv
import gzip
import json
import math
import shutil
import statistics
from decimal import Decimal

from openalex import (
    CONFIG, PAGE_SIZE, REPORTS, ROOT, WORK_FIELDS, OpenAlex, OpenAlexError,
    collection_years, country_codes, exclusive_run,
    utc_now, work_filter, work_page_params, write_json, year_counts,
)


def preflight(client, anonymous, sensitivity=False):
    allowance, list_cost = (
        (None, Decimal("0.0001")) if anonymous else client.allowance()
    )
    years = collection_years(sensitivity)
    sample = country_codes()
    counts, count_entry = year_counts(
        client, work_filter(years.start, years.stop - 1, sample, "expanded"), years
    )
    pilots = []
    pilot_years = {years.start, years.stop - 1} if not anonymous else {years.stop - 1}
    for year in sorted(pilot_years):
        entry = client.works(work_page_params(year, sample, "*"))
        response = entry["response"]
        records = response["results"]
        valid = (
            len(records) == min(PAGE_SIZE, counts[year])
            and all(set(WORK_FIELDS).issubset(work) for work in records)
            and [work["id"] for work in records] == sorted({work["id"] for work in records})
            and all(work["publication_year"] == year for work in records)
            and all(work["type"] in CONFIG["publication_types"] for work in records)
            and all(isinstance(work["authorships"], list) for work in records)
            and response["meta"]["count"] == counts[year]
            and (counts[year] <= PAGE_SIZE or response["meta"].get("next_cursor"))
        )
        if not valid or not records:
            raise OpenAlexError(f"The {year} pilot did not match the declared filters or selected fields.")
        pilots.append({
            "year": year,
            "retrieved_at_utc": entry["retrieved_at_utc"],
            "records": len(records),
            "compressed_entry_bytes": len(gzip.compress(json.dumps(entry).encode(), mtime=0)),
            "runtime_seconds": entry.get("request_elapsed_seconds"),
            "reported_database_ms": response["meta"].get("db_response_time_ms"),
        })
    pages = sum(math.ceil(value / PAGE_SIZE) for value in counts.values())
    # Certain cursor traversals may expose one final empty page per year.
    max_pages = pages + len(years)
    estimate = max_pages * list_cost
    pace = CONFIG["openalex"]["requests_per_second"]
    observed_page_seconds = statistics.mean(
        max(p["runtime_seconds"] or 0, (p["reported_database_ms"] or 0) / 1000, 1 / pace)
        for p in pilots
    )
    # Authenticated page timings already include the allowance check.
    # An anonymous pilot measures the page only, so allow one extra pacing interval.
    estimated_seconds_per_page = observed_page_seconds + (1 / pace if anonymous else 0)
    report = {
        "generated_at_utc": utc_now(),
        "mode": "anonymous_scoping_only" if anonymous else "authenticated",
        "allowance_before_queries": allowance,
        "grouped_count_retrieved_at_utc": count_entry["retrieved_at_utc"],
        "scope": {"iso2": sample, "start": years.start, "end": years.stop - 1, "ai": "expanded"},
        "request_signature": work_page_params(years.start, sample, "*"),
        "eligible_unique_works": sum(counts.values()),
        "eligible_works_by_year": counts,
        "pilots": pilots,
        "planned_list_pages": pages,
        "conservative_list_page_estimate": max_pages,
        "planned_authentication_checks_up_to": max_pages,
        "estimated_list_usage_usd": str(estimate),
        "estimated_cash_spend_usd": "0.00",
        "estimated_active_collection_minutes": round(
            max(2 / pace, estimated_seconds_per_page) * max_pages / 60, 1
        ),
        "new_account_pacing": "First $1 is capped at $0.10 per five minutes by OpenAlex.",
        "estimated_compressed_cache_bytes": round(
            statistics.mean(p["compressed_entry_bytes"] for p in pilots) * pages
        ),
        "available_local_disk_bytes": shutil.disk_usage(ROOT).free,
        "estimate_excludes": "Reset waits, retries, singleton requests, and derived datasets.",
    }
    if not anonymous:
        report["allowance_after_queries"], _ = client.allowance()
    report_name = "openalex_scout" if anonymous else "openalex_preflight"
    suffix = f"_{years.start}" if sensitivity else ""
    filename = f"{report_name}{suffix}.json"
    write_json(REPORTS / filename, report)
    print(json.dumps(report, indent=2))


def counts(client, anonymous=False):
    years = collection_years()
    baseline_start, baseline_end = CONFIG["baseline_years"]
    baseline_years = range(baseline_start, baseline_end + 1)
    national, worldwide, baseline = [], [], []
    queries = []
    for iso2 in [*country_codes(), None]:
        scopes = [iso2] if iso2 else []
        total, total_source = year_counts(client, work_filter(years.start, years.stop - 1, scopes), years)
        ai, ai_source = year_counts(client, work_filter(years.start, years.stop - 1, scopes, "primary"), years)
        queries.extend((total_source, ai_source))
        if any(ai[year] > total[year] for year in years):
            raise OpenAlexError(f"AI exceeded total works for {iso2 or 'the world'}.")
        table = national if iso2 else worldwide
        for year in years:
            row = {"year": year, "total_publications": total[year], "ai_publications": ai[year]}
            table.append({"country": iso2, **row} if iso2 else row)
        if iso2:
            baseline_counts, baseline_source = year_counts(
                client, work_filter(baseline_start, baseline_end, scopes), baseline_years
            )
            queries.append(baseline_source)
            baseline.append({
                "country": iso2,
                "baseline_research_output": sum(baseline_counts.values()) / len(baseline_years),
            })
    for filename, rows in (
        ("publication_counts.csv", national),
        ("publication_counts_world.csv", worldwide),
        ("baseline_research_output.csv", baseline),
    ):
        if anonymous:
            filename = f"scout_{filename}"
        path = ROOT / "data/processed" / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        with temporary.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        temporary.replace(path)
    name = "openalex_scout_counts.json" if anonymous else "openalex_counts_manifest.json"
    write_json(REPORTS / name, {
        "mode": "anonymous_scoping_only" if anonymous else "authenticated",
        "queries": [
            {
                "retrieved_at_utc": entry["retrieved_at_utc"],
                "parameters": entry["params"],
                "total_records": entry["response"]["meta"]["count"],
            }
            for entry in queries
        ],
    })
    print(f"Saved {len(national)} country-year counts, {len(worldwide)} worldwide counts and {len(baseline)} baselines.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("scout", "scout-counts", "preflight", "preflight-extension", "counts"))
    flags = parser.parse_args()
    anonymous = flags.command in {"scout", "scout-counts"}
    try:
        with exclusive_run(), OpenAlex(anonymous=anonymous) as client:
            if flags.command in {"scout-counts", "counts"}:
                counts(client, anonymous)
            else:
                preflight(client, anonymous, sensitivity=flags.command == "preflight-extension")
    except OpenAlexError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
