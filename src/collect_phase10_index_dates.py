"""Sample OpenAlex index-entry dates with the same follow-up across cohorts."""

import argparse
import json
from collections import Counter
from datetime import date
from decimal import Decimal
from itertools import product

from build_phase6_baseline import COUNTRIES, read_csv, sha256, write_csv
from collect_phase10_coverage import DATA
from openalex import RESERVE, OpenAlex, exclusive_run, read_works_cache, utc_now, work_filter, write_json

ARCHIVE = DATA / "index_date_sample_manifest.json"
YEARS = (2015, 2019, 2024)
SAMPLE_SIZE = 100
SEED = 7161
MAG_LOAD_DATE = "2016-06-24"


def specifications():
    codes = [r["iso2"] for r in read_csv(COUNTRIES)]
    for code, year in product(codes, YEARS):
        yield code, year, {
            "filter": work_filter(year, year, [code]), "sample": SAMPLE_SIZE, "seed": SEED,
            "per_page": SAMPLE_SIZE, "select": "id,publication_year,created_date",
        }


def summarize(archive):
    table = []
    for query in archive["samples"]:
        year = query["publication_year"]
        cutoff = date(year + 1, 12, 31)
        counts = Counter()
        late_years = []
        for stamp, n in query["created_date_counts"].items():
            if stamp == "missing":
                counts["missing_dates"] += n
            elif stamp == MAG_LOAD_DATE:
                counts["legacy_mag_date"] += n
            else:
                recorded = date.fromisoformat(stamp)
                if recorded.year < year:
                    counts["before_publication_year"] += n
                else:
                    category = "after_publication_year_plus_one" if recorded > cutoff else "by_end_of_following_year"
                    counts[category] += n
                    if recorded > cutoff:
                        late_years.append(recorded.year)
        evaluated = counts["after_publication_year_plus_one"] + counts["by_end_of_following_year"]
        if sum(counts.values()) != SAMPLE_SIZE:
            raise ValueError("Sample date buckets do not account for all sampled records.")
        table.append({
            "iso2": query["iso2"], "publication_year": year, "sampled_works": SAMPLE_SIZE,
            "nonlegacy_dates_on_or_after_publication_year": evaluated,
            "legacy_mag_date": counts["legacy_mag_date"], "before_publication_year": counts["before_publication_year"],
            "missing_dates": counts["missing_dates"], "by_end_of_following_year": counts["by_end_of_following_year"],
            "after_publication_year_plus_one": counts["after_publication_year_plus_one"],
            "late_pct_of_evaluable_sample": (100 * counts["after_publication_year_plus_one"] / evaluated
                                            if evaluated else None),
            "latest_year_among_late_dates": max(late_years, default=None),
        })
    return table


def collect():
    DATA.mkdir(parents=True, exist_ok=True)
    jobs = list(specifications())
    with exclusive_run(), OpenAlex() as client:
        before, price = client.allowance()
        uncached = sum(read_works_cache(p, authenticated=True) is None for _, _, p in jobs)
        if Decimal(str(before["daily_remaining_usd"])) - price * uncached < RESERVE:
            raise ValueError("The proposed ingestion-date samples exceed the verified free allowance.")
        archived = []
        for code, year, query in jobs:
            receipt = client.works(query)
            works = receipt["response"]["results"]
            if len(works) != SAMPLE_SIZE or len({r["id"] for r in works}) != SAMPLE_SIZE:
                raise ValueError(f"Unexpected sample size or duplicate works for {code}, {year}.")
            if any(row["publication_year"] != year for row in works):
                raise ValueError("A sampled publication was assigned to another cohort.")
            dates = Counter((row.get("created_date") or "missing")[:10] for row in works)
            archived.append({
                "iso2": code, "publication_year": year, "query": query, "retrieved_at_utc": receipt["retrieved_at_utc"],
                "created_date_counts": dict(sorted(dates.items())),
            })
        after, _ = client.allowance()
    return {
        "completed_at_utc": utc_now(), "before": before, "after": after,
        "new_queries": uncached, "samples": archived, "cash_spent_usd": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    if parser.parse_args().collect:
        write_json(ARCHIVE, collect())
    manifest = json.loads(ARCHIVE.read_text())
    expected = {(code, year): query for code, year, query in specifications()}
    observed = {(row["iso2"], row["publication_year"]): row["query"] for row in manifest["samples"]}
    if observed != expected or len(manifest["samples"]) != len(expected):
        raise ValueError("Index-date samples do not match the frozen country and cohort specification.")
    table = summarize(manifest)
    write_csv(DATA / "index_date_sample_summary.csv", table)
    print(f"Index-date summary: {len(table)} country-year samples; receipt {sha256(ARCHIVE)[:12]}.")


if __name__ == "__main__":
    main()
