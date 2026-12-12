"""Verify the archived OpenAlex exports and build work, authorship, and work-country Parquet."""

import csv
import gzip
import hashlib
import json
import re
import tempfile
from collections import Counter
from contextlib import ExitStack
from datetime import date
from pathlib import Path
from urllib.parse import unquote

import pyarrow as pa
import pyarrow.parquet as pq

from openalex import CACHE, CONFIG, REPORTS, ROOT, collection_years, country_codes, write_json

OUTPUT = ROOT / "data/processed/phase2"
BATCH_SIZE = 12000
WORK_ID = re.compile(r"https://openalex\.org/W[0-9]+")
COUNTRY = re.compile(r"[A-Z]{2}")
POSITIONS = {"first", "middle", "last"}
SUBFIELD_AI = CONFIG["ai_subfields"]["artificial_intelligence"]
SUBFIELD_CV = CONFIG["ai_subfields"]["computer_vision_and_pattern_recognition"]
AI_DEFINITIONS = [
    ("ai_primary", pa.bool_()), ("ai_strict", pa.bool_()), ("ai_expanded", pa.bool_()),
]
STRING_LIST = pa.list_(pa.string())
INSTITUTION = pa.struct([
    ("id", pa.string()), ("name", pa.string()), ("country", pa.string()), ("ror", pa.string()),
])
WORK = pa.schema([
    ("work_id", pa.string()), ("doi", pa.string()), ("title", pa.string()),
    ("year", pa.int16()), ("publication_date", pa.date32()), ("publication_type", pa.string()),
    ("date_matches_year", pa.bool_()), ("retraction_verified_by", pa.string()),
    ("topic_subfields", pa.list_(pa.int16())), ("primary_subfield", pa.int16()),
    *AI_DEFINITIONS, ("countries", STRING_LIST), ("api_author_countries", STRING_LIST),
    ("all_countries_count", pa.int16()), ("api_countries_distinct_count", pa.int16()),
    ("country_count_disagrees", pa.bool_()), ("institution_adds_country", pa.bool_()),
    ("unmapped_development_countries", STRING_LIST), ("authorship_count", pa.int32()),
    ("byline_authorship_count", pa.int32()), ("authors_without_country", pa.int32()),
    ("affiliation_incomplete", pa.bool_()), ("initially_truncated", pa.bool_()),
    ("authorships_hydrated", pa.bool_()), ("truncated_unresolved", pa.bool_()),
    ("author_list_at_source_limit", pa.bool_()),
    ("first_author_status", pa.string()), ("first_author_countries", STRING_LIST),
    ("first_author_multinational", pa.bool_()), ("first_author_multiple_institutions", pa.bool_()),
    ("first_author_affiliation_incomplete", pa.bool_()), ("any_multinational_author", pa.bool_()),
])
AUTHORSHIP = pa.schema([
    ("work_id", pa.string()), ("year", pa.int16()), ("byline_index", pa.int32()),
    ("author_id", pa.string()), ("raw_author_name", pa.string()), ("author_position", pa.string()),
    ("is_corresponding", pa.bool_()), ("countries", STRING_LIST),
    ("api_countries", STRING_LIST), ("institution_countries", STRING_LIST),
    ("institutions", pa.list_(INSTITUTION)), ("raw_affiliation_strings", STRING_LIST),
    ("has_unlinked_affiliation_text", pa.bool_()), ("affiliation_country_missing", pa.bool_()),
    ("affiliation_incomplete", pa.bool_()), ("multinational_affiliations", pa.bool_()),
])
WORK_COUNTRY = pa.schema([
    ("work_id", pa.string()), ("year", pa.int16()), ("country", pa.string()),
    ("publication_type", pa.string()), *AI_DEFINITIONS, ("api_focal_membership", pa.bool_()),
    ("fractional_credit", pa.float64()), ("all_countries_count", pa.int16()),
    ("affiliation_incomplete", pa.bool_()), ("collaboration", pa.string()),
    ("observed_international_affiliations", pa.bool_()), ("confirmed_cross_border_coauthorship", pa.bool_()),
    ("mixed_north_south_partners", pa.bool_()), ("foreign_partners", STRING_LIST),
    ("unknown_foreign_partners", STRING_LIST), ("single_author_multinational_only", pa.bool_()),
    ("first_author_countries", STRING_LIST), ("first_author_multinational", pa.bool_()),
    ("first_author_local_inclusive", pa.bool_()), ("first_author_local_exclusive", pa.bool_()),
])
SCHEMAS = {"publications": WORK, "authorships": AUTHORSHIP, "publication_country": WORK_COUNTRY}


def country_set(values):
    return {
        value.strip().upper() for value in values
        if isinstance(value, str) and COUNTRY.fullmatch(value.strip().upper())
        and value.strip().upper() not in {"XX", "ZZ"}
    }


def code_of(topic):
    subfield = (topic or {}).get("subfield") or {}
    tail = str(subfield.get("id") or "").rstrip("/").rsplit("/", 1)[-1]
    return int(tail) if tail.isdecimal() else None


def ai_flags(work):
    subfields = sorted({value for topic in work.get("topics") or [] if (value := code_of(topic)) is not None})
    primary = code_of(work.get("primary_topic"))
    return subfields, primary, {
        "ai_primary": SUBFIELD_AI in subfields,
        "ai_strict": primary == SUBFIELD_AI,
        "ai_expanded": SUBFIELD_AI in subfields or SUBFIELD_CV in subfields,
    }


def doi_id(value):
    if not value:
        return None
    normalized = re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value.strip(), flags=re.I)
    return unquote(normalized).casefold() or None


def authorship(work_id, year, index, source):
    institutions = [
        {"id": i.get("id"), "name": i.get("display_name"), "country": i.get("country_code"), "ror": i.get("ror")}
        for i in source.get("institutions") or []
    ]
    api = country_set(source.get("countries") or [])
    institutional = country_set(i["country"] for i in institutions)
    combined = api | institutional
    missing_institution = any(not country_set([i["country"]]) for i in institutions)
    return {
        "work_id": work_id, "year": year, "byline_index": index,
        "author_id": (source.get("author") or {}).get("id"), "raw_author_name": source.get("raw_author_name"),
        "author_position": source.get("author_position"), "is_corresponding": source.get("is_corresponding"),
        "countries": sorted(combined), "api_countries": sorted(api), "institution_countries": sorted(institutional),
        "institutions": institutions, "raw_affiliation_strings": source.get("raw_affiliation_strings") or [],
        "has_unlinked_affiliation_text": any(
            entry.get("raw_affiliation_string") and not entry.get("institution_ids")
            for entry in source.get("affiliations") or []
        ),
        "affiliation_country_missing": not combined,
        "affiliation_incomplete": not combined or missing_institution,
        "multinational_affiliations": len(combined) > 1,
    }


def country_row(work, byline, country, groups):
    partners = set(work["countries"]) - {country}
    foreign_developed = {p for p in partners if groups.get(p) == "developed"}
    foreign_developing = {p for p in partners if groups.get(p) == "developing"}
    unknown = partners - foreign_developed - foreign_developing
    if foreign_developed:
        collaboration = "north_south"
    elif unknown or work["affiliation_incomplete"]:
        collaboration = "unknown"
    elif foreign_developing:
        collaboration = "south_south"
    else:
        collaboration = "domestic"

    local_authors = {a["byline_index"] for a in byline if country in a["countries"]}
    foreign_authors = {a["byline_index"] for a in byline if set(a["countries"]) - {country}}
    confirmed = bool(local_authors and foreign_authors and len(local_authors | foreign_authors) > 1)
    single_author_only = (
        bool(partners and not confirmed and len(local_authors) == len(foreign_authors) == 1
             and local_authors == foreign_authors)
    )

    first_countries = set(work["first_author_countries"] or [])
    first_incomplete = work["first_author_affiliation_incomplete"]
    inclusive = True if country in first_countries else (False if first_countries and not first_incomplete else None)
    exclusive = False if first_countries - {country} else (True if country in first_countries and not first_incomplete else None)
    return {
        "work_id": work["work_id"], "year": work["year"], "country": country,
        "publication_type": work["publication_type"],
        **{key: work[key] for key, _ in AI_DEFINITIONS},
        "api_focal_membership": country in work["api_author_countries"],
        "fractional_credit": 1.0 / work["all_countries_count"],
        "all_countries_count": work["all_countries_count"],
        "affiliation_incomplete": work["affiliation_incomplete"], "collaboration": collaboration,
        "observed_international_affiliations": bool(partners), "confirmed_cross_border_coauthorship": confirmed,
        "mixed_north_south_partners": bool(foreign_developed and foreign_developing),
        "foreign_partners": sorted(partners), "unknown_foreign_partners": sorted(unknown),
        "single_author_multinational_only": single_author_only,
        "first_author_countries": work["first_author_countries"],
        "first_author_multinational": work["first_author_multinational"],
        "first_author_local_inclusive": inclusive, "first_author_local_exclusive": exclusive,
    }


def prepare_work(source, year, focal, groups):
    identifier = source.get("id")
    if not isinstance(identifier, str) or not WORK_ID.fullmatch(identifier):
        return "invalid_openalex_id", None
    if source.get("publication_year") != year:
        return "wrong_source_year", None
    if source.get("type") not in CONFIG["publication_types"]:
        return "ineligible_publication_type", None
    if source.get("is_retracted") is True:
        return "explicit_retraction", None
    subfields, primary_subfield, flags = ai_flags(source)
    if not flags["ai_expanded"]:
        return "outside_expanded_ai_definition", None

    authors = [authorship(identifier, year, i, data) for i, data in enumerate(source.get("authorships") or [], 1)]
    byline = [a for a in authors if a["author_position"] in POSITIONS]
    firsts = [a for a in byline if a["author_position"] == "first"]
    first = firsts[0] if len(firsts) == 1 else None
    first_countries = first["countries"] if first else []
    first_status = "ambiguous_position" if len(firsts) > 1 else "missing_position"
    if first:
        first_status = "country_known" if first_countries else "country_missing"
    countries = {c for a in authors for c in a["countries"]}
    api_countries = {c for a in authors for c in a["api_countries"]}
    published = source.get("publication_date")
    try:
        published = date.fromisoformat(published) if published else None
    except ValueError:
        published = None
    api_count = source.get("countries_distinct_count")
    country_disagreement = api_count is not None and len(api_countries) != api_count
    initially_truncated = bool(source.get("is_authors_truncated"))
    hydrated = bool(source.get("authorships_hydrated"))
    truncated = initially_truncated and not hydrated
    at_limit = len(authors) >= 5000
    work = {
        "work_id": identifier, "doi": doi_id(source.get("doi")), "title": source.get("display_name"),
        "year": year, "publication_date": published, "publication_type": source["type"],
        "date_matches_year": published.year == year if published else None,
        "retraction_verified_by": "record" if source.get("is_retracted") is False else "archived_api_filter",
        "topic_subfields": subfields, "primary_subfield": primary_subfield, **flags,
        "countries": sorted(countries), "api_author_countries": sorted(api_countries),
        "all_countries_count": len(countries), "api_countries_distinct_count": api_count,
        "country_count_disagrees": country_disagreement, "institution_adds_country": bool(countries - api_countries),
        "unmapped_development_countries": sorted(countries - groups.keys()),
        "authorship_count": len(authors), "byline_authorship_count": len(byline),
        "authors_without_country": sum(a["affiliation_country_missing"] for a in byline),
        "affiliation_incomplete": (
            not byline or truncated or at_limit or country_disagreement
            or any(a["affiliation_incomplete"] for a in byline)
        ),
        "initially_truncated": initially_truncated, "authorships_hydrated": hydrated,
        "truncated_unresolved": truncated, "author_list_at_source_limit": at_limit,
        "first_author_status": first_status, "first_author_countries": first_countries,
        "first_author_multinational": len(first_countries) > 1,
        "first_author_multiple_institutions": bool(first and len(first["institutions"]) > 1),
        "first_author_affiliation_incomplete": not first or first["affiliation_incomplete"],
        "any_multinational_author": any(a["multinational_affiliations"] for a in authors),
    }
    return None, (work, authors, [country_row(work, byline, country, groups) for country in sorted(focal & countries)])


class ParquetBatch:
    def __init__(self, path, schema, stack):
        self.schema = schema
        self.rows = []
        self.writer = stack.enter_context(pq.ParquetWriter(path, schema, compression="zstd"))

    def add(self, rows):
        self.rows.extend(rows)
        if len(self.rows) >= BATCH_SIZE:
            self.flush()

    def flush(self):
        if self.rows:
            self.writer.write_table(pa.Table.from_pylist(self.rows, schema=self.schema))
            self.rows.clear()


def load_coverage(sensitivity):
    years = collection_years(sensitivity)
    suffix = f"_{years.start}" if sensitivity else ""
    manifest = json.loads((REPORTS / f"extraction_manifest{suffix}.json").read_text())
    preflight = json.loads((REPORTS / f"openalex_preflight{suffix}.json").read_text())
    if (
        manifest["state"] != "complete"
        or set(manifest["partitions"]) != {str(year) for year in years}
        or "is_retracted:false" not in preflight["request_signature"]["filter"].split(",")
    ):
        raise ValueError("An archived extraction is incomplete or lacks a documented retraction filter.")
    return manifest["partitions"]


def prepare_period(partitions, folder, groups, seen):
    focal = set(country_codes())
    quality = {}
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        temp = Path(scratch)
        with ExitStack() as stack:
            tables = {name: ParquetBatch(temp / f"{name}.parquet", schema, stack) for name, schema in SCHEMAS.items()}
            exclusion_path = temp / "exclusions.csv"
            exclusions = csv.writer(stack.enter_context(exclusion_path.open("w", newline="")))
            exclusions.writerow(["source_year", "work_id", "reason"])
            for key, expected in partitions.items():
                year = int(key)
                digest = hashlib.sha256()
                counts = Counter()
                reasons = Counter()
                with gzip.open(CACHE / expected["filename"], "rb") as raw:
                    for line in raw:
                        digest.update(line)
                        counts["source_rows"] += 1
                        source = json.loads(line)
                        reason, rows = prepare_work(source, year, focal, groups)
                        if reason is None and source["id"] in seen:
                            reason = "repeated_openalex_id"
                        if reason:
                            reasons[reason] += 1
                            exclusions.writerow([year, source.get("id"), reason])
                            continue
                        seen.add(source["id"])
                        work, authors, countries = rows
                        tables["publications"].add([work])
                        tables["authorships"].add(authors)
                        tables["publication_country"].add(countries)
                        counts.update(publications=1, authorships=len(authors), publication_country_links=len(countries))
                if counts["source_rows"] != expected["records"] or digest.hexdigest() != expected["uncompressed_sha256"]:
                    raise ValueError(f"The local {year} extraction failed checksum or row-count verification.")
                quality[year] = {
                    **counts, "excluded": sum(reasons.values()), "excluded_by_reason": dict(reasons),
                    "verified_source_sha256": digest.hexdigest(),
                }
                print(f"{year}: prepared {counts['publications']:,} works and {counts['authorships']:,} authorships.", flush=True)
            for table in tables.values():
                table.flush()
        for artifact in temp.iterdir():
            artifact.replace(folder / artifact.name)
    return quality


def main():
    with (ROOT / "data/validation/unctad_development_status.csv").open(newline="") as stream:
        groups = {row["iso2"]: row["development_group"] for row in csv.DictReader(stream) if row["iso2"]}
    seen = set()
    report = {}
    for period, extension in (("primary", False), ("extension", True)):
        folder = OUTPUT / period
        folder.mkdir(parents=True, exist_ok=True)
        report[period] = prepare_period(load_coverage(extension), folder, groups, seen)
    write_json(OUTPUT / "ingest_quality.json", report)


if __name__ == "__main__":
    main()
