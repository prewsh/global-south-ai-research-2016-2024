"""Build the country-year inputs and audit the Phase 2 Parquet outputs."""

import csv
import json
from pathlib import Path

import duckdb

from openalex import CONFIG, REPORTS, ROOT, collection_years, country_codes, write_json
from prepare_publications import OUTPUT

DATA = ROOT / "data/processed"
TABLES = ROOT / "outputs/tables"

PRIMARY_COUNTS = {
    "ai_expanded": "expanded_ai_publications",
    "ai_primary": "primary_ai_publications",
    "ai_strict": "strict_ai_publications",
    "ai_primary_article": "primary_ai_articles",
}
COLLABORATION = ("domestic", "south_south", "north_south", "unknown")
ACTIVITY = {
    "ai_expanded": "ai_expanded",
    "ai_primary": "ai_primary",
    "ai_strict": "ai_strict",
    "ai_primary_article": "ai_primary AND publication_type = 'article'",
    "primary_affiliations_incomplete": "ai_primary AND affiliation_incomplete",
    "primary_international_affiliations": "ai_primary AND observed_international_affiliations",
    "primary_confirmed_cross_border": "ai_primary AND confirmed_cross_border_coauthorship",
    "primary_mixed_north_south": "ai_primary AND mixed_north_south_partners",
    "primary_single_author_multinational_only": "ai_primary AND single_author_multinational_only",
    "primary_first_author_multinational": "ai_primary AND first_author_multinational",
    **{f"primary_collaboration_{c}": f"ai_primary AND collaboration = '{c}'" for c in COLLABORATION},
    **{
        f"primary_local_first_{definition}_{measure}": (
            "ai_primary AND confirmed_cross_border_coauthorship AND "
            f"first_author_local_{definition} {condition}"
        )
        for definition in ("inclusive", "exclusive")
        for measure, condition in (("numerator", "IS TRUE"), ("denominator", "IS NOT NULL"))
    },
}


def scalar_row(db, sql):
    cursor = db.execute(sql)
    return dict(zip([col[0] for col in cursor.description], cursor.fetchone()))


def atomic_csv(path, rows):
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def register_inputs(db, period, suffix):
    for table in ("publications", "authorships", "publication_country"):
        db.read_parquet(str(OUTPUT / period / f"{table}.parquet")).create_view(table)
    for name, path in (
        ("benchmarks", DATA / ("publication_counts_2025.csv" if suffix else "publication_sensitivity_counts.csv")),
        ("economics", DATA / f"worldbank_indicators{suffix}.csv"),
        ("countries", ROOT / "config/countries.csv"),
        ("baseline", DATA / "baseline_publication_counts.csv"),
    ):
        db.read_csv(str(path), header=True).create_view(name)


def build_activity(db):
    counts = [f"count(*) FILTER (WHERE {condition}) AS {name}" for name, condition in ACTIVITY.items()]
    matching_counts = [
        f"count(*) FILTER (WHERE api_focal_membership AND ({ACTIVITY[name]})) AS {name}_api_compatible"
        for name in PRIMARY_COUNTS
    ]
    credits = [
        f"sum(fractional_credit ORDER BY work_id) FILTER (WHERE {name}) AS {name}_fractional"
        for name in ("ai_primary", "ai_strict", "ai_expanded")
    ]
    metrics = ",\n".join(counts + matching_counts + credits)
    db.execute(f"""
        CREATE TEMP TABLE annual_activity AS
        SELECT country, year, {metrics}
        FROM publication_country
        GROUP BY country, year
    """)


def country_year(db, extension):
    fields = ",\n".join(
        [f"coalesce(x.{name}, 0) AS {name}_local" for name in ACTIVITY]
        + [f"coalesce(x.{name}_fractional, 0) AS {name}_fractional_local"
           for name in ("ai_primary", "ai_strict", "ai_expanded")]
    )
    api = ",\n".join(f"g.{name} AS {name}_api, w.{name} AS {name}_world_api" for name in [
        "total_publications", "primary_ai_publications", "strict_ai_publications",
        "expanded_ai_publications", "total_articles", "primary_ai_articles",
    ])
    db.execute(f"""
        CREATE TEMP TABLE country_year AS
        WITH baseline_means AS (
            SELECT country, avg(total_publications) AS baseline_scientific_output
            FROM baseline
            GROUP BY country
        )
        SELECT
            g.scope AS country, c.country AS country_name, c.iso3, c.region, g.year::INTEGER AS year,
            c.baseline_income_group, c.baseline_gdp_per_capita_ppp, c.baseline_population,
            b.baseline_scientific_output,
            e.population, e.gdp_per_capita_ppp, e.gdp_ppp, e.rd_expenditure_pct_gdp,
            e.researchers_per_million, e.internet_use_pct,
            {api},
            {fields}
        FROM benchmarks g
        JOIN benchmarks w ON w.year = g.year AND w.scope = 'world'
        JOIN countries c ON c.iso2 = g.scope
        JOIN economics e ON e.iso3 = c.iso3 AND e.year = g.year
        JOIN baseline_means b ON b.country = g.scope
        LEFT JOIN annual_activity x ON x.country = g.scope AND x.year = g.year
        ORDER BY g.year, g.scope
    """)
    duration = collection_years(extension)
    actual = set(db.execute("SELECT country, year FROM country_year").fetchall())
    expected = {(c, y) for c in country_codes() for y in duration}
    if actual != expected or db.execute("SELECT count(*) FROM country_year").fetchone()[0] != len(expected):
        raise ValueError("Missing or duplicated country-year observations after the source joins.")


def reconcile(db, period):
    rows = []
    for local, source in PRIMARY_COUNTS.items():
        records = db.execute(f"""
            SELECT c.country, c.year, c.{source}_api,
                coalesce(a.{local}_api_compatible, 0),
                c.{local}_local
            FROM country_year c
            LEFT JOIN annual_activity a USING (country, year)
            ORDER BY c.year, c.country
        """).fetchall()
        for country, year, count, api_compatible, local_count in records:
            rows.append({
                "period": period, "country": country, "year": year, "definition": local,
                "grouped_api_count": count, "corpus_api_country_count": api_compatible,
                "corpus_institution_augmented_count": local_count,
                "corpus_api_minus_grouped": api_compatible - count,
                "institution_country_increment": local_count - api_compatible,
            })
    return rows


def verify_period(db):
    publications = scalar_row(db, """
        SELECT count(*) AS works, count(DISTINCT work_id) AS distinct_ids,
            count(*) FILTER (WHERE doi IS NULL) AS missing_doi,
            count(*) FILTER (WHERE title IS NULL OR trim(title) = '') AS missing_title,
            count(*) FILTER (WHERE publication_date IS NULL) AS missing_or_invalid_publication_date,
            count(*) FILTER (WHERE NOT date_matches_year) AS publication_date_year_disagrees,
            count(*) FILTER (WHERE retraction_verified_by = 'archived_api_filter') AS retraction_filter_only,
            count(*) FILTER (WHERE ai_primary) AS primary_ai_works,
            count(*) FILTER (WHERE ai_strict) AS strict_ai_works,
            count(*) FILTER (WHERE ai_strict AND NOT ai_primary) AS strict_without_primary,
            count(*) FILTER (WHERE ai_expanded) AS expanded_ai_works,
            count(*) FILTER (WHERE authorship_count = 0) AS works_without_authorships,
            count(*) FILTER (WHERE length(countries) = 0) AS works_without_country,
            count(*) FILTER (WHERE authors_without_country > 0) AS works_with_country_missing_for_byline_author,
            count(*) FILTER (WHERE affiliation_incomplete) AS works_with_incomplete_affiliations,
            count(*) FILTER (WHERE first_author_status <> 'country_known') AS works_with_unknown_first_author_country,
            count(*) FILTER (WHERE first_author_status IN ('missing_position','ambiguous_position')) AS first_author_position_unusable,
            count(*) FILTER (WHERE first_author_multinational) AS multinational_first_author,
            count(*) FILTER (WHERE first_author_multiple_institutions) AS multi_institution_first_author,
            count(*) FILTER (WHERE any_multinational_author) AS works_with_any_multinational_author,
            count(*) FILTER (WHERE initially_truncated) AS initially_truncated,
            count(*) FILTER (WHERE authorships_hydrated) AS fully_retrieved_after_truncation,
            count(*) FILTER (WHERE truncated_unresolved) AS unresolved_truncation,
            count(*) FILTER (WHERE author_list_at_source_limit) AS at_source_author_limit,
            count(*) FILTER (WHERE country_count_disagrees) AS api_distinct_country_count_disagrees,
            count(*) FILTER (WHERE institution_adds_country) AS institution_added_country,
            count(*) FILTER (WHERE length(unmapped_development_countries) > 0) AS works_with_unmapped_development_status,
            count(*) FILTER (WHERE NOT EXISTS (
                SELECT 1 FROM publication_country pc WHERE pc.work_id = publications.work_id
            )) AS works_without_focal_link
        FROM publications
    """)
    publications["unmapped_development_codes"] = dict(db.execute("""
        SELECT code, count(*) FROM publications, unnest(unmapped_development_countries) AS t(code)
        GROUP BY code ORDER BY code
    """).fetchall())
    authorships = scalar_row(db, """
        SELECT count(*) AS rows, count(DISTINCT (work_id, byline_index)) AS unique_authorships,
            count(*) FILTER (WHERE author_id IS NULL) AS missing_openalex_author_id,
            count(*) FILTER (WHERE author_position IS NULL) AS no_byline_position,
            count(*) FILTER (WHERE affiliation_country_missing) AS country_missing,
            count(*) FILTER (WHERE affiliation_incomplete) AS missing_or_partial_country,
            count(*) FILTER (WHERE length(institutions) = 0) AS no_matched_institutions,
            count(*) FILTER (WHERE has_unlinked_affiliation_text) AS with_unlinked_affiliation_text,
            count(*) FILTER (WHERE multinational_affiliations) AS multinational_affiliations
        FROM authorships
    """)
    links = scalar_row(db, """
        SELECT count(*) AS rows, count(DISTINCT (work_id, country)) AS unique_links,
            count(*) FILTER (WHERE collaboration = 'unknown') AS unknown_collaboration,
            count(*) FILTER (WHERE mixed_north_south_partners) AS known_mixed_partners,
            count(*) FILTER (WHERE single_author_multinational_only) AS single_multinational_author_only,
            count(*) FILTER (WHERE observed_international_affiliations
                AND NOT confirmed_cross_border_coauthorship) AS international_affiliations_without_cross_border_confirmation,
            count(*) FILTER (WHERE confirmed_cross_border_coauthorship) AS confirmed_cross_border_coauthorship,
            count(*) FILTER (WHERE confirmed_cross_border_coauthorship
                AND first_author_local_inclusive IS NULL) AS confirmed_cross_border_missing_inclusive_first_author,
            count(*) FILTER (WHERE confirmed_cross_border_coauthorship
                AND first_author_local_exclusive IS NULL) AS confirmed_cross_border_missing_exclusive_first_author,
            count(*) FILTER (WHERE fractional_credit IS NULL
                OR abs(fractional_credit * all_countries_count - 1) > 1e-12) AS invalid_fractional_rows
        FROM publication_country
    """)
    if (
        publications["works"] != publications["distinct_ids"]
        or authorships["rows"] != authorships["unique_authorships"]
        or links["rows"] != links["unique_links"] or links["invalid_fractional_rows"]
        or db.execute("""
            SELECT count(*) FROM (
                SELECT work_id FROM publication_country
                GROUP BY work_id HAVING sum(fractional_credit) > 1.000000001
            )
        """).fetchone()[0]
        or db.execute("""
            SELECT count(*) FROM annual_activity WHERE ai_primary <>
                primary_collaboration_domestic + primary_collaboration_south_south
                + primary_collaboration_north_south + primary_collaboration_unknown
        """).fetchone()[0]
    ):
        raise ValueError("Work IDs, links, fractions, or collaboration partitions failed validation.")
    return {"publications": publications, "authorships": authorships, "publication_country": links}


def assemble_period(period, extension):
    suffix = f"_{CONFIG['sensitivity_year']}" if extension else ""
    label = str(CONFIG["sensitivity_year"]) if extension else "_".join(map(str, CONFIG["study_years"]))
    with duckdb.connect() as db:
        register_inputs(db, period, suffix)
        build_activity(db)
        country_year(db, extension)
        quality = verify_period(db)
        recon = reconcile(db, period)
        cursor = db.execute("SELECT * FROM country_year")
        rows = [dict(zip([col[0] for col in cursor.description], row)) for row in cursor.fetchall()]
        atomic_csv(DATA / f"country_year_{label}.csv", rows)
        parquet = OUTPUT / period / "country_year.parquet"
        temporary = parquet.with_suffix(".tmp")
        db.table("country_year").write_parquet(str(temporary), compression="zstd")
        temporary.replace(parquet)
        quality["country_year_rows"] = len(rows)
        quality["world_bank_missing_country_years"] = {
            key: sum(row[key] is None for row in rows) for key in CONFIG["world_bank_indicators"]
        }
    return quality, recon


def audit_dois():
    with duckdb.connect() as db:
        paths = [str(OUTPUT / period / "publications.parquet") for period in ("primary", "extension")]
        db.read_parquet(paths).project("work_id, doi, year, publication_type").create_view("works")
        repeated = db.sql("""
            SELECT doi, count(*) AS work_ids, list(work_id ORDER BY work_id) AS ids,
                   list(DISTINCT year ORDER BY year) AS years,
                   list(DISTINCT publication_type ORDER BY publication_type) AS types
            FROM works WHERE doi IS NOT NULL
            GROUP BY doi HAVING count(*) > 1
            ORDER BY doi
        """)
        repeated.create_view("repeated_dois")
        result = scalar_row(db, """
            SELECT count(*) AS shared_doi_groups, coalesce(sum(work_ids), 0)::INTEGER AS work_ids_in_groups,
                count(*) FILTER (WHERE length(years) > 1) AS shared_dois_across_publication_years
            FROM repeated_dois
        """)
        duplicate_paths = db.execute("SELECT count(*) - count(DISTINCT work_id) FROM works").fetchone()[0]
        if duplicate_paths:
            raise ValueError("The analytical periods overlap on an OpenAlex work ID.")
        path = OUTPUT / "shared_doi_audit.parquet"
        temporary = path.with_suffix(".tmp")
        repeated.write_parquet(str(temporary), compression="zstd")
        temporary.replace(path)
        return result


def main():
    per_year = json.loads((OUTPUT / "ingest_quality.json").read_text())
    report = {"cash_spend_usd": 0, "openalex_data_requests": 0, "ingest_per_year": per_year}
    audits = []
    for period, extension in (("primary", False), ("extension", True)):
        report[period], recon = assemble_period(period, extension)
        published = report[period]["publications"]
        expected = per_year[period]
        actual = {
            "publications": published["works"],
            "authorships": report[period]["authorships"]["rows"],
            "publication_country_links": report[period]["publication_country"]["rows"],
        }
        if any(count != sum(year.get(table, 0) for year in expected.values()) for table, count in actual.items()):
            raise ValueError("Parquet rows do not match ingestion totals.")
        audits.extend(recon)
    report["deduplication"] = audit_dois()
    report["reconciliation"] = {}
    for period in ("primary", "extension"):
        report["reconciliation"][period] = {}
        for definition in PRIMARY_COUNTS:
            deltas = [x["corpus_api_minus_grouped"] for x in audits
                      if x["period"] == period and x["definition"] == definition]
            report["reconciliation"][period][definition] = {
                "comparison_cells": len(deltas),
                "exact_matches": sum(v == 0 for v in deltas),
                "absolute_differences_total": sum(map(abs, deltas)),
                "max_absolute_difference": max(map(abs, deltas)),
                "signed_difference_total": sum(deltas),
            }
    write_json(REPORTS / "phase2_data_quality.json", report)
    atomic_csv(TABLES / "phase2_count_reconciliation.csv", audits)
    print(f"Saved {report['primary']['country_year_rows']} primary and {report['extension']['country_year_rows']} extension country-year rows.")


if __name__ == "__main__":
    main()
