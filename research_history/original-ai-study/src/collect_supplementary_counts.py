"""Audit the frozen primary aggregates and collect additional grouped publication counts."""

import argparse
import csv
import json
from statistics import mean

from openalex import (
    CONFIG, REPORTS, ROOT, OpenAlex, OpenAlexError, collection_years, country_codes,
    exclusive_run, read_works_cache, unpack_year_counts, work_filter, write_json, year_counts,
)

PROCESSED = ROOT / "data/processed"
VARIANTS = {
    "strict_ai_publications": ("strict", None),
    "expanded_ai_publications": ("expanded", None),
    "total_articles": (None, ["article"]),
    "primary_ai_articles": ("primary", ["article"]),
}


def read_csv(filename):
    with (PROCESSED / filename).open(newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(filename, rows):
    path = PROCESSED / filename
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def audit_primary_counts():
    scout_path = REPORTS / "openalex_scout_counts.json"
    scout = json.loads(scout_path.read_text())
    cases = scout["queries"]
    has_archived_buckets = all("count_by_year" in query for query in cases)
    sources = {query["parameters"]["filter"]: query for query in cases}
    years = collection_years()
    start, end = CONFIG["baseline_years"]
    baseline_years = range(start, end + 1)
    countries = country_codes()
    national, world, baselines = [], [], []

    def cached_counts(filter_value, query_years):
        source = sources.pop(filter_value)
        parameters = source["parameters"]
        if parameters != {"filter": filter_value, "group_by": "publication_year", "per_page": 100}:
            raise OpenAlexError(f"Unexpected aggregate query for {filter_value}.")
        entry = read_works_cache(parameters, authenticated=False)
        archived = source.get("count_by_year")
        if entry is not None:
            if entry["retrieved_at_utc"] != source["retrieved_at_utc"]:
                raise OpenAlexError(f"Timestamp mismatch for {filter_value}.")
            result = unpack_year_counts(entry, query_years)
            if archived is not None and {int(year): count for year, count in archived.items()} != result:
                raise OpenAlexError(f"Archived counts differ from the original response for {filter_value}.")
        elif archived is not None:
            result = {int(year): count for year, count in archived.items()}
            if set(result) != set(query_years) or any(type(count) is not int or count < 0 for count in result.values()):
                raise OpenAlexError(f"Invalid archived counts for {filter_value}.")
        else:
            raise OpenAlexError(f"Missing original grouped response for {filter_value}.")
        source["count_by_year"] = result
        if sum(result.values()) != source["total_records"]:
            raise OpenAlexError(f"Grouped result did not match the source manifest for {filter_value}.")
        return result

    for country in [*countries, None]:
        focal = [country] if country else []
        total = cached_counts(work_filter(years.start, years.stop - 1, focal), years)
        primary = cached_counts(work_filter(years.start, years.stop - 1, focal, "primary"), years)
        for year in years:
            if primary[year] > total[year]:
                raise OpenAlexError(f"Primary AI count exceeds the scientific total for {country or 'world'}, {year}.")
            row = {
                "year": str(year),
                "total_publications": str(total[year]),
                "ai_publications": str(primary[year]),
            }
            if country:
                national.append({"country": country, **row})
            else:
                world.append(row)
        if country:
            baseline = cached_counts(work_filter(start, end, focal), baseline_years)
            baselines.extend(
                {"country": country, "year": year, "total_publications": count}
                for year, count in baseline.items()
            )

    for filename, rebuilt in (
        ("scout_publication_counts.csv", national),
        ("scout_publication_counts_world.csv", world),
    ):
        if read_csv(filename) != rebuilt:
            raise OpenAlexError(f"The saved CSV does not match the original grouped data: {filename}.")
    baseline_means = {
        c: mean(row["total_publications"] for row in baselines if row["country"] == c)
        for c in countries
    }
    if {
        row["country"]: float(row["baseline_research_output"])
        for row in read_csv("scout_baseline_research_output.csv")
    } != baseline_means or sources:
        raise OpenAlexError("The baseline averages or grouped-query audit did not match the saved inputs.")
    if not has_archived_buckets:
        write_json(scout_path, scout)
    write_csv("baseline_publication_counts.csv", baselines)
    print(
        f"Verified {len(national)} country-years, {len(world)} worldwide years, "
        f"and {len(baselines)} baseline country-years from {len(cases)} saved grouped queries."
    )
    return {(row.get("country"), int(row["year"])): row for row in [*national, *world]}


def additional_counts(client, original):
    study = collection_years()
    extension = CONFIG["sensitivity_year"]
    years = range(study.start, extension + 1)
    results, queries = [], []

    def grouped(query_years, scope, ai=None, types=None):
        counts, source = year_counts(
            client, work_filter(query_years.start, query_years.stop - 1, scope, ai, types), query_years
        )
        queries.append({
            "parameters": source["params"],
            "retrieved_at_utc": source["retrieved_at_utc"],
            "authenticated": source["authenticated"],
            "total_records": source["response"]["meta"]["count"],
            "count_by_year": counts,
        })
        return counts

    for country in [*country_codes(), None]:
        focal = [country] if country else []
        baseline_extension = {
            "total_publications": grouped(range(extension, extension + 1), focal)[extension],
            "ai_publications": grouped(range(extension, extension + 1), focal, "primary")[extension],
        }
        variants = {
            name: grouped(years, focal, ai, types)
            for name, (ai, types) in VARIANTS.items()
        }
        for year in years:
            main = baseline_extension if year == extension else original[country, year]
            total, primary = int(main["total_publications"]), int(main["ai_publications"])
            row = {name: counts[year] for name, counts in variants.items()}
            if not (
                row["strict_ai_publications"] <= primary <= row["expanded_ai_publications"] <= total
                and row["primary_ai_articles"] <= min(primary, row["total_articles"])
                and row["total_articles"] <= total
            ):
                raise OpenAlexError(f"Publication count subsets disagree for {country or 'world'}, {year}.")
            results.append({
                "scope": country or "world",
                "year": year,
                "total_publications": total,
                "primary_ai_publications": primary,
                **row,
            })
        print(f"Checked grouped aggregates for {country or 'world'}.", flush=True)

    primary = [row for row in results if row["year"] in study]
    extension_rows = [row for row in results if row["year"] == extension]
    write_csv("publication_sensitivity_counts.csv", primary)
    write_csv(f"publication_counts_{extension}.csv", extension_rows)
    write_json(REPORTS / "openalex_supplementary_counts.json", {
        "primary_period": list(CONFIG["study_years"]),
        "sensitivity_year": extension,
        "primary_totals_and_primary_ai": "Verified cached OpenAlex responses; see openalex_scout_counts.json.",
        "baseline_2013_2015": "Verified and unpacked from the cached OpenAlex responses.",
        "additional_grouped_queries": queries,
    })
    print(f"Saved {len(primary)} primary-period rows and {len(extension_rows)} separate extension rows.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-only", action="store_true", help="Verify the existing cache without API requests.")
    args = parser.parse_args()
    try:
        original = audit_primary_counts()
        if not args.audit_only:
            with exclusive_run(), OpenAlex() as client:
                client.allowance()
                additional_counts(client, original)
    except (KeyError, OpenAlexError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
