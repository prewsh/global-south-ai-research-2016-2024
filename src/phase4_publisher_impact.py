"""Quantify the effect of verified ineligible works without changing the frozen corpus."""

from collections import Counter

import duckdb

from analyze_phase3 import read_csv
from openalex import ROOT, country_codes
from phase4_sensitivity import OUT, write_rows
from prepare_publications import OUTPUT as PARQUET


def main():
    decisions = read_csv(OUT / "publisher_confirmed_exclusions.csv")
    exclusion_ids = {row["work_id"] for row in decisions if row["verified_type"] == "conference_abstract"}
    if len(exclusion_ids) != len(decisions):
        raise ValueError("Only distinct, source-verified conference abstracts enter this adjustment.")
    with duckdb.connect() as db:
        db.read_parquet(str(PARQUET / "primary/publications.parquet")).create_view("works")
        values = db.execute("""
            SELECT work_id, year, publication_type, api_author_countries, ai_primary, ai_strict, ai_expanded
            FROM works WHERE work_id IN (SELECT unnest(?))
        """, [sorted(exclusion_ids)]).fetchall()
    if len(values) != len(exclusion_ids):
        raise ValueError("The publisher exclusions did not link to the frozen OpenAlex corpus.")

    removed = Counter()
    focal = set(country_codes())
    for _, year, work_type, countries, primary, strict, expanded in values:
        flags = {
            "total_publications": True, "primary_ai_publications": primary,
            "strict_ai_publications": strict, "expanded_ai_publications": expanded,
            "total_articles": work_type == "article",
            "primary_ai_articles": primary and work_type == "article",
        }
        for member in [*sorted(focal.intersection(countries)), "world"]:
            for measure, eligible in flags.items():
                removed[member, year, measure] += int(eligible)
    aggregate = read_csv(ROOT / "data/processed/publication_sensitivity_counts.csv")
    core = {(row["scope"], int(row["year"])): row for row in aggregate}
    fields = ("total_publications", "primary_ai_publications", "strict_ai_publications",
              "expanded_ai_publications", "total_articles", "primary_ai_articles")
    affected_years = sorted({row[1] for row in values})
    corrections = []
    for year in affected_years:
        for c in [*sorted(focal), "world"]:
            row = core[c, year]
            revisions = {
                "scope": c, "year": year,
                **{f"{field}_removed": removed[c, year, field] for field in fields},
            }
            for definition in ("primary", "expanded"):
                ai = f"{definition}_ai_publications"
                old_local = int(row[ai]) / int(row["total_publications"])
                corrected_local = ((int(row[ai]) - removed[c, year, ai])
                                   / (int(row["total_publications"]) - removed[c, year, "total_publications"]))
                world = core["world", year]
                old_world = int(world[ai]) / int(world["total_publications"])
                corrected_world = ((int(world[ai]) - removed["world", year, ai])
                                   / (int(world["total_publications"]) - removed["world", year, "total_publications"]))
                revisions[f"{definition}_share_change_pp"] = 100 * (corrected_local - old_local)
                revisions[f"{definition}_relative_specialization_change"] = corrected_local / corrected_world - old_local / old_world
            corrections.append(revisions)
    write_rows(OUT / "publisher_exclusion_impact.csv", corrections)
    print(f"Quantified {len(values)} source-verified exclusions in {len(affected_years)} publication year.")


if __name__ == "__main__":
    main()
