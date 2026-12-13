"""Select DOI-verifiable works for a manual publisher metadata audit."""

import csv
from pathlib import Path

import duckdb

from openalex import ROOT
from prepare_publications import OUTPUT

DESTINATION = ROOT / "outputs/tables/phase4/publisher_audit_sample.csv"
REGION_ORDER = {
    "Africa": ("EG", "KE", "NG", "ZA"),
    "Asia": ("BD", "ID", "MY", "PK", "VN"),
    "Latin America": ("BR", "CO", "MX"),
}
CATEGORIES = ("domestic", "south_south", "north_south", "unknown")
PERIODS = ((2016, 2018), (2019, 2021), (2022, 2024))


def select():
    rows = []
    with duckdb.connect() as db:
        db.read_parquet(str(OUTPUT / "primary/publications.parquet")).create_view("works")
        db.read_parquet(str(OUTPUT / "primary/publication_country.parquet")).create_view("links")
        db.read_parquet(str(OUTPUT / "primary/authorships.parquet")).create_view("authors")
        countries = [code for group in REGION_ORDER.values() for code in group]
        seen = set()
        for index, country in enumerate(countries):
            category = CATEGORIES[index % len(CATEGORIES)]
            low, high = PERIODS[(index // len(CATEGORIES) + index % 4) % len(PERIODS)]
            target = "conference-paper" if index % 3 == 2 else "article"
            candidates = db.execute("""
                SELECT w.work_id, w.doi, w.title, w.year, w.publication_type,
                       array_to_string(w.countries, '|') AS recorded_oa_countries,
                       array_to_string(w.first_author_countries, '|') AS recorded_oa_first_countries,
                       a.raw_author_name AS recorded_oa_first_name
                FROM links l JOIN works w USING (work_id)
                LEFT JOIN authors a ON a.work_id = l.work_id AND a.author_position = 'first'
                WHERE l.country = ? AND w.year BETWEEN ? AND ? AND l.collaboration = ?
                    AND l.ai_primary AND w.doi LIKE '10.%/%' AND w.title IS NOT NULL AND trim(w.title) <> ''
                ORDER BY (w.publication_type <> ?), md5('phase4-publisher-v1:' || w.work_id)
            """, (country, low, high, category, target))
            keys = [column[0] for column in candidates.description]
            record = next((dict(zip(keys, r)) for r in candidates.fetchall() if r[0] not in seen), None)
            if record is None:
                raise ValueError(f"No DOI-bearing eligible work in the planned stratum for {country}.")
            seen.add(record["work_id"])
            rows.append({
                "focal_country": country, "period": f"{low}-{high}", "collaboration_stratum": category,
                "preferred_type": target, **record,
            })
    return rows


def main():
    rows = select()
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    with DESTINATION.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for item in rows:
        print(item["focal_country"], item["doi"], item["title"])


if __name__ == "__main__":
    main()
