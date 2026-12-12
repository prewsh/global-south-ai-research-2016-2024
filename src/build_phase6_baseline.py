"""Verify the expanded sample and build a frozen, pre-analysis baseline screen."""

import argparse
import csv
import hashlib
import json
import time
from collections import Counter
from decimal import Decimal
from itertools import combinations
from math import log, sqrt
from statistics import mean, stdev

import world_bank
from openalex import (
    CONFIG, RESERVE, ROOT, OpenAlex, OpenAlexError, exclusive_run, read_works_cache,
    utc_now, work_filter, write_json, year_counts,
)

DATA = ROOT / "data/phase6"
COUNTRIES = ROOT / "config/countries.csv"
INPUTS = DATA / "phase6_inputs.json"
ARCHIVED_BASELINE = ROOT / "data/processed/baseline_publication_counts.csv"
SOURCE_MANIFEST = ROOT / "data/validation/source_manifest.json"
BASELINE = range(CONFIG["baseline_years"][0], CONFIG["baseline_years"][1] + 1)
STUDY = range(CONFIG["study_years"][0], CONFIG["study_years"][1] + 1)
BASELINE_FY = CONFIG["baseline_income_fiscal_year"]
ALTERNATIVE_FY = CONFIG["alternative_income_fiscal_year"]
INCOME_RANK = {value: index for index, value in enumerate(world_bank.INCOME_LABELS.values())}
INDICATORS = {key: CONFIG["world_bank_indicators"][key]
              for key in ("population", "real_gdp_per_capita_ppp")}
OVERLAP_SCOPES = {"KE", "ID", "CO"}
PEER_MEASURES = ("population", "real_gdp_per_capita_ppp", "scientific_publications")


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def write_csv(path, rows, fieldnames=None):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames or list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive_counts():
    return {
        (row["country"], int(row["year"])): int(row["total_publications"])
        for row in read_csv(ARCHIVED_BASELINE) if int(row["year"]) in BASELINE
    }


def world_bank_extract(countries):
    manifest = json.loads(SOURCE_MANIFEST.read_text())
    codes = {row["iso3"] for row in countries}
    files = {
        "income": "historical_income.xlsx",
        **{key: f"{indicator}.zip" for key, indicator in INDICATORS.items()},
    }
    sources = {}
    for key, filename in files.items():
        relative = f"data/raw/worldbank/{filename}"
        expected = manifest[relative]
        path = ROOT / relative
        if not path.exists() or sha256(path) != expected["sha256"]:
            raise ValueError(f"Restore the World Bank archive matching the source manifest: {relative}")
        sources[key] = {"path": relative, **expected}

    incomes = {}
    for fiscal_year in range(BASELINE.start, STUDY.stop + 1):
        path = ROOT / sources["income"]["path"]
        categories = world_bank.read_income_groups(path, f"FY{fiscal_year % 100:02d}")
        incomes[str(fiscal_year)] = {code: categories[code] for code in sorted(codes)}

    baseline = {}
    for metric, indicator in INDICATORS.items():
        version, values = world_bank.series_from_zip(
            ROOT / sources[metric]["path"], codes, BASELINE, indicator
        )
        if version != sources[metric]["version"]:
            raise ValueError(f"Source date mismatch for {indicator}")
        baseline[metric] = {
            code: {year: values[code, year] for year in BASELINE} for code in sorted(codes)
        }
    return {"sources": sources, "income_by_fiscal_year": incomes, "baseline_indicators": baseline}


def collect_counts(countries, archived):
    have_archive = {code for code, _ in archived}
    first_pass = {
        row["iso2"]: (BASELINE if row["iso2"] in OVERLAP_SCOPES or row["iso2"] not in have_archive
                      else range(BASELINE.start, BASELINE.start + 1))
        for row in countries
    }
    contingency = {
        scope: BASELINE for scope, years in first_pass.items() if years != BASELINE
    }
    max_queries = len(first_pass) + len(contingency)
    queries = []
    overlaps = []
    started = time.monotonic()
    with exclusive_run(), OpenAlex() as client:
        preflight_at = utc_now()
        before, price = client.allowance()
        before_remaining = Decimal(str(before["daily_remaining_usd"]))
        estimate = price * max_queries
        if before_remaining - estimate < RESERVE:
            raise OpenAlexError("Insufficient verified free allowance for the baseline and its overlap check.")

        print(f"Preflight passed: up to {max_queries} grouped calls and ${estimate} of free allowance.", flush=True)

        def run(scope, years):
            work_scope = work_filter(years.start, years.stop - 1, [scope])
            params = {"filter": work_scope, "group_by": "publication_year", "per_page": 100}
            cached = read_works_cache(params, authenticated=True) is not None
            counts, entry = year_counts(client, work_scope, years)
            if not all(counts.values()):
                raise OpenAlexError(f"Unexpected empty baseline count for {scope}.")
            queries.append({
                "iso2": scope, "parameters": params, "cache_hit": cached,
                "retrieved_at_utc": entry["retrieved_at_utc"], "annual_counts": counts,
                "eligible_records_in_grouped_query": sum(counts.values()),
            })
            return counts

        for scope, years in first_pass.items():
            counts = run(scope, years)
            if scope in OVERLAP_SCOPES:
                for year in (2013, 2014):
                    original = archived[scope, year]
                    overlaps.append({
                        "iso2": scope, "year": year, "archived_total": original,
                        "new_total": counts[year], "difference": counts[year] - original,
                    })
        refresh = any(row["difference"] for row in overlaps)
        if refresh:
            for scope, years in contingency.items():
                run(scope, years)
        after, _ = client.allowance()

    new_calls = sum(not query["cache_hit"] for query in queries)
    return {
        "preflight_at_utc": preflight_at,
        "budget_before": before, "budget_after": after,
        "nominal_grouped_query_cost_usd": str(price),
        "reserve_usd": str(RESERVE), "cash_spent_usd": 0,
        "worst_case_successful_list_calls_planned": max_queries,
        "worst_case_nominal_usage_usd": str(estimate),
        "estimated_active_seconds_without_retries": [20, 90],
        "duration_seconds": round(time.monotonic() - started, 2),
        "new_successful_list_calls": new_calls,
        "cache_hits": len(queries) - new_calls,
        "observed_account_usage_change_usd": str(
            before_remaining - Decimal(str(after["daily_remaining_usd"]))
        ) if before["resets_at"] == after["resets_at"] else None,
        "archived_baseline_path": str(ARCHIVED_BASELINE.relative_to(ROOT)),
        "archived_baseline_sha256": sha256(ARCHIVED_BASELINE),
        "refreshed_2013_2014_for_all_countries": refresh,
        "overlap_checks": overlaps,
        "queries": queries,
    }


def income_tables(countries, fiscal):
    expected = {
        (region, group): 3
        for region in ("Africa", "Asia", "Latin America")
        for group in ("lower_middle_income", "upper_middle_income")
    }
    if len(countries) != 18 or len({row["iso3"] for row in countries}) != 18:
        raise ValueError("The expanded sample must contain 18 distinct countries.")
    if Counter((row["region"], row["fy2016_income_group"]) for row in countries) != expected:
        raise ValueError("Expected three countries per region and FY2016 group.")
    history = []
    for country in countries:
        code = country["iso3"]
        if fiscal[str(BASELINE_FY)][code] != country["fy2016_income_group"]:
            raise ValueError(f"FY2016 mismatch for {code}")
        for year in STUDY:
            previous = fiscal[str(year)][code]
            current = fiscal[str(year + 1)][code]
            change = INCOME_RANK[current] - INCOME_RANK[previous]
            direction = "up" if change > 0 else "down" if change < 0 else "stable"
            history.append({
                **country, "calendar_year": year, "fy2015_income_group": fiscal[str(ALTERNATIVE_FY)][code],
                "july_fiscal_year": year + 1, "effective_date": f"{year}-07-01",
                "gni_reference_calendar_year": year - 1, "july_income_group": current,
                "january_fiscal_year": year, "january_income_group": previous,
                "transition_direction": direction, "baseline_boundary_event": bool(change and year == STUDY.start),
            })
    return history, [row for row in history if row["transition_direction"] != "stable"]


def baseline_tables(countries, inputs):
    collection = inputs["openalex"]
    if sha256(ARCHIVED_BASELINE) != collection["archived_baseline_sha256"]:
        raise ValueError("Archived baseline differs from the Phase 6 input fingerprint.")
    counts = {} if collection["refreshed_2013_2014_for_all_countries"] else archive_counts()
    origins = {key: "archived_2013_2015_openalex_counts" for key in counts}
    for query in collection["queries"]:
        for year, count in query["annual_counts"].items():
            key = (query["iso2"], int(year))
            counts[key] = count
            origins[key] = "phase6_grouped_openalex_counts"

    series = inputs["world_bank"]["baseline_indicators"]
    annual, profiles = [], []
    for country in countries:
        code = country["iso3"]
        country_rows = []
        for year in BASELINE:
            key = (country["iso2"], year)
            population = int(series["population"][code][str(year)])
            gdp_pc = float(series["real_gdp_per_capita_ppp"][code][str(year)])
            pubs = counts[key]
            if min(population, gdp_pc, pubs) <= 0:
                raise ValueError(f"Unusable baseline value for {code} in {year}.")
            country_rows.append({
                **country, "year": year, "population": population, "real_gdp_per_capita_ppp": gdp_pc,
                "scientific_publications": pubs, "publications_per_million": 1_000_000 * pubs / population,
                "publication_count_source": origins[key],
            })
        annual.extend(country_rows)
        population_sum = sum(row["population"] for row in country_rows)
        publication_sum = sum(row["scientific_publications"] for row in country_rows)
        profiles.append({
            **country,
            **{f"mean_{metric}": mean(row[metric] for row in country_rows) for metric in PEER_MEASURES},
            "pooled_publications_per_million": 1_000_000 * publication_sum / population_sum,
        })
    return annual, profiles


def peer_tables(profiles):
    for measure in PEER_MEASURES:
        values = [log(row[f"mean_{measure}"]) for row in profiles]
        center, scale = mean(values), stdev(values)
        for profile, value in zip(profiles, values):
            profile[f"z_log_{measure}"] = (value - center) / scale
    pairs = []
    for left, right in combinations(profiles, 2):
        if left["region"] == right["region"] or left["fy2016_income_group"] != right["fy2016_income_group"]:
            continue
        gaps = {measure: left[f"z_log_{measure}"] - right[f"z_log_{measure}"] for measure in PEER_MEASURES}
        rms = sqrt(mean([gap ** 2 for gap in gaps.values()]))
        maximum = max(abs(gap) for gap in gaps.values())
        pairs.append({
            "country_a": left["iso2"], "country_b": right["iso2"],
            "region_a": left["region"], "region_b": right["region"],
            "fy2016_income_group": left["fy2016_income_group"], "rms_z_gap": rms, "max_abs_z_gap": maximum,
            "close_on_baseline_screen": rms <= 1 and maximum <= 1.5,
            **{f"z_gap_{key}": value for key, value in gaps.items()},
        })
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true", help="Collect only the guarded Phase 6 baseline queries")
    args = parser.parse_args()
    countries = read_csv(COUNTRIES)
    if args.collect:
        wb = world_bank_extract(countries)
        income_tables(countries, wb["income_by_fiscal_year"])
        counts = collect_counts(countries, archive_counts())
        inputs = {"recorded_at_utc": counts["preflight_at_utc"], "world_bank": wb, "openalex": counts}
        write_json(INPUTS, inputs)
    inputs = json.loads(INPUTS.read_text())
    history, events = income_tables(countries, inputs["world_bank"]["income_by_fiscal_year"])
    annual, profiles = baseline_tables(countries, inputs)
    pairs = peer_tables(profiles)
    outputs = {
        "income_history": history, "income_transitions": events, "baseline_country_year": annual,
        "baseline_profiles": profiles, "baseline_peer_distances": pairs,
    }
    for name, rows in outputs.items():
        write_csv(DATA / f"{name}.csv", rows)
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
