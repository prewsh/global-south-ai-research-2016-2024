"""Calculate compatible country-fractional specialization from grouped OpenAlex counts."""

import argparse
import json
from decimal import Decimal
from fractions import Fraction

import duckdb

from analyze_phase3 import read_csv
from openalex import (
    OpenAlex, OpenAlexError, REPORTS, RESERVE, ROOT, collection_years, country_codes, exclusive_run,
    work_filter, year_counts, write_json,
)
from phase4_sensitivity import OUT, write_rows
from prepare_publications import OUTPUT as PARQUET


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


def primary_ai_local_histograms():
    with duckdb.connect() as db:
        db.read_parquet(str(PARQUET / "primary/publication_country.parquet")).create_view("links")
        rows = db.execute("""
            SELECT country, year, all_countries_count, count(*) FROM links
            WHERE ai_primary AND api_focal_membership GROUP BY country, year, all_countries_count
        """).fetchall()
    hist = {}
    for country, year, k, n in rows:
        hist.setdefault((country, year), {})[k] = n
    return hist


def query_fractional_data(client):
    allowance, unit_cost = client.allowance()
    years = collection_years()
    countries = country_codes()
    max_new_queries = 2 * (len(years) * len(countries) + 1)
    cost = unit_cost * max_new_queries
    if Decimal(str(allowance["daily_remaining_usd"])) - cost < RESERVE:
        raise OpenAlexError("The fractional aggregate estimate exceeds the remaining free budget.")
    manifest = {
        "allowance_before_queries": allowance, "max_new_grouped_requests": max_new_queries,
        "conservative_free_usage_estimate_usd": str(cost), "cash_spend_usd": 0,
        "grouped_world": {}, "grouped_country": [],
    }
    for definition in ("all", "primary"):
        value = work_filter(years.start, years.stop - 1, ai=None if definition == "all" else "primary")
        data, entry = year_counts(client, value + ",countries_distinct_count:>0", years)
        if entry["response"]["meta"].get("timed_out"):
            raise OpenAlexError("A worldwide fractional count returned an incomplete response.")
        manifest["grouped_world"][definition] = {
            "parameters": entry["params"], "retrieved_at_utc": entry["retrieved_at_utc"], "count_by_year": data,
        }
    for country in countries:
        for year in years:
            for definition in ("all", "primary"):
                value = work_filter(year, year, [country], ai=None if definition == "all" else "primary")
                params = {"filter": value, "group_by": "countries_distinct_count", "per_page": 100}
                entry = client.works(params)
                buckets = parse_country_buckets(entry["response"])
                manifest["grouped_country"].append({
                    "parameters": entry["params"], "retrieved_at_utc": entry["retrieved_at_utc"],
                    "count_by_distinct_country_count": buckets,
                })
        print(f"Retrieved country-count buckets for {country}.", flush=True)
    manifest["allowance_after_queries"], _ = client.allowance()
    return manifest


def assemble_fractional_data(manifest):
    years = collection_years()
    countries = country_codes()
    histograms = primary_ai_local_histograms()
    panel = {(r["scope"], int(r["year"])): r for r in read_csv(ROOT / "data/processed/publication_sensitivity_counts.csv")}
    stored = {
        entry["parameters"]["filter"]: {
            int(k): n for k, n in entry["count_by_distinct_country_count"].items()
        }
        for entry in manifest["grouped_country"]
    }
    if len(stored) != 2 * len(years) * len(countries):
        raise ValueError("The archived fractional country-count queries are incomplete or duplicated.")
    world = {
        definition: {int(year): count for year, count in record["count_by_year"].items()}
        for definition, record in manifest["grouped_world"].items()
    }
    rows = []
    for country in countries:
        for year in years:
            pair = {
                name: stored[work_filter(year, year, [country], ai=ai)]
                for name, ai in (("all", None), ("primary", "primary"))
            }
            if any(n > pair["all"].get(k, 0) for k, n in pair["primary"].items()):
                raise OpenAlexError(f"Fractional primary AI is not a subset of scientific output for {country}, {year}.")
            expected = panel[country, year]
            rows.append({
                "country": country, "year": year,
                "fractional_ai_works": float(fractional_total(pair["primary"])),
                "fractional_all_science_works": float(fractional_total(pair["all"])),
                "world_fractional_ai_works": world["primary"][year],
                "world_fractional_all_science_works": world["all"][year],
                "nation_whole_ai_among_buckets": sum(pair["primary"].values()),
                "nation_whole_science_among_buckets": sum(pair["all"].values()),
                "nation_ai_difference_from_archived": sum(pair["primary"].values()) - int(expected["primary_ai_publications"]),
                "nation_science_difference_from_archived": sum(pair["all"].values()) - int(expected["total_publications"]),
                "ai_histogram_matches_frozen_corpus": pair["primary"] == histograms.get((country, year), {}),
                "world_ai_without_country_against_archive": int(panel["world", year]["primary_ai_publications"]) - world["primary"][year],
                "world_science_without_country_against_archive": int(panel["world", year]["total_publications"]) - world["all"][year],
            })
    return rows


def pooled_specialization(rows):
    result = []
    for country in country_codes():
        periods = []
        for label, low, high in (("early", 2016, 2018), ("recent", 2022, 2024)):
            subset = [r for r in rows if r["country"] == country and low <= r["year"] <= high]
            national = sum(r["fractional_ai_works"] for r in subset) / sum(r["fractional_all_science_works"] for r in subset)
            world = sum(r["world_fractional_ai_works"] for r in subset) / sum(r["world_fractional_all_science_works"] for r in subset)
            periods.append({f"{label}_fractional_ai_share_pct": 100 * national,
                            f"{label}_relative_fractional_specialization": national / world})
        early, recent = periods
        result.append({
            "country": country, **early, **recent,
            "change_fractional_ai_share_pp": recent["recent_fractional_ai_share_pct"] - early["early_fractional_ai_share_pct"],
            "change_relative_fractional_specialization": recent["recent_relative_fractional_specialization"] - early["early_relative_fractional_specialization"],
        })
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-manifest", action="store_true", help="Rebuild from the archived grouped counts offline.")
    report = REPORTS / "phase4_fractional_query_manifest.json"
    if parser.parse_args().from_manifest:
        manifest = json.loads(report.read_text())
        rows = assemble_fractional_data(manifest)
    else:
        with exclusive_run(), OpenAlex() as client:
            manifest = query_fractional_data(client)
            rows = assemble_fractional_data(manifest)
        write_json(report, manifest)
    write_rows(OUT / "fractional_country_year.csv", rows)
    write_rows(OUT / "fractional_specialization.csv", pooled_specialization(rows))
    print(f"Saved compatible fractional denominators for {len(rows)} country-years.")


if __name__ == "__main__":
    main()
