"""Resume and verify a year-partitioned collection after authenticated preflight."""

import argparse
import gzip
import hashlib
import json
import re
import sqlite3
from contextlib import closing
from decimal import Decimal

from openalex import (
    CACHE, PAGE_SIZE, REPORTS, RESERVE, WORK_FIELDS, OpenAlex, OpenAlexError,
    collection_years, country_codes,
    exclusive_run, utc_now, work_page_params, write_json,
)


def open_checkpoint(path):
    database = sqlite3.connect(path)
    database.executescript("""
        CREATE TABLE IF NOT EXISTS state (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            specification TEXT NOT NULL,
            next_cursor TEXT,
            pages INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS works (
            id TEXT PRIMARY KEY,
            item TEXT NOT NULL,
            needs_complete_authorship INTEGER NOT NULL
        );
    """)
    return database


def collect_year(database, client, year, countries, expected, snapshot):
    params = work_page_params(year, countries, "*")
    specification = json.dumps([params, expected, snapshot], sort_keys=True)
    with database:
        database.execute("INSERT OR IGNORE INTO state (id, specification, next_cursor) VALUES (1, ?, '*')",
                         (specification,))
    current_spec, cursor, pages = database.execute(
        "SELECT specification, next_cursor, pages FROM state WHERE id = 1"
    ).fetchone()
    if specification != current_spec:
        raise OpenAlexError(f"The {year} checkpoint belongs to a different extraction plan.")

    while cursor is not None:
        params["cursor"] = cursor
        page = client.works(params)["response"]
        if page["meta"]["count"] != expected:
            raise OpenAlexError(f"OpenAlex's {year} count changed during collection. Check the cache and preflight.")
        records = page["results"]
        next_cursor = page["meta"].get("next_cursor")
        if next_cursor == cursor or (not records and next_cursor) or len(records) > PAGE_SIZE:
            raise OpenAlexError(f"OpenAlex returned inconsistent pagination for {year}.")
        if any(
            work["publication_year"] != year or not re.fullmatch(r"https://openalex.org/W\d+", work["id"])
            for work in records
        ):
            raise OpenAlexError(f"OpenAlex returned a work outside the planned {year} partition.")
        ids = [work["id"] for work in records]
        last = database.execute("SELECT id FROM works ORDER BY id DESC LIMIT 1").fetchone()
        if ids != sorted(set(ids)) or (ids and last and ids[0] <= last[0]):
            raise OpenAlexError(f"OpenAlex IDs did not advance strictly in the {year} partition.")
        try:
            with database:
                database.executemany(
                    "INSERT INTO works VALUES (?, ?, ?)",
                    [(work["id"], json.dumps(work), int(work["is_authors_truncated"])) for work in records],
                )
                database.execute("UPDATE state SET next_cursor = ?, pages = pages + 1", (next_cursor,))
        except sqlite3.IntegrityError:
            raise OpenAlexError(f"Duplicate OpenAlex work within the {year} partition.") from None
        cursor = next_cursor
        pages += 1
        if pages % 25 == 0:
            print(f"{year}: {pages} pages saved, {expected:,} works expected.", flush=True)

    unique = database.execute("SELECT COUNT(*) FROM works").fetchone()[0]
    if unique != expected:
        raise OpenAlexError(f"{year} has {unique:,} distinct works, expected {expected:,}.")
    for work_id, item in database.execute(
        "SELECT id, item FROM works WHERE needs_complete_authorship = 1"
    ).fetchall():
        selected = ",".join(field for field in WORK_FIELDS if field != "is_authors_truncated")
        full = client.works({"select": selected}, work_id=work_id.rsplit("/", 1)[-1])["response"]
        work = json.loads(item)
        authorships = full.get("authorships", [])
        if full.get("id") != work_id or len(authorships) <= len(work["authorships"]):
            raise OpenAlexError(f"Singleton authorships did not resolve the truncated list for {work_id}.")
        work["authorships"] = authorships
        work["authorships_hydrated"] = True
        with database:
            database.execute(
                "UPDATE works SET item = ?, needs_complete_authorship = 0 WHERE id = ?",
                (json.dumps(work), work_id),
            )
    return unique, pages


def export_partition(database, year):
    path = CACHE / f"works_{year}.jsonl.gz"
    temporary = path.with_suffix(".tmp")
    digest = hashlib.sha256()
    with gzip.open(temporary, "wb") as output:
        for item, in database.execute("SELECT item FROM works ORDER BY id"):
            line = item.encode() + b"\n"
            output.write(line)
            digest.update(line)
    temporary.replace(path)
    return path.name, digest.hexdigest()


def run(client, sensitivity=False):
    allowance, _ = client.allowance()
    years = collection_years(sensitivity)
    start, end = years.start, years.stop - 1
    suffix = f"_{start}" if sensitivity else ""
    preflight_path = REPORTS / f"openalex_preflight{suffix}.json"
    if not preflight_path.exists():
        target = "preflight-extension" if sensitivity else "preflight"
        raise OpenAlexError(f"Run make {target} before collecting publications.")
    plan = json.loads(preflight_path.read_text())
    countries = country_codes()
    expected = plan.get("eligible_works_by_year", {})
    if (
        plan.get("mode") != "authenticated"
        or plan.get("scope") != {"iso2": countries, "start": start, "end": end, "ai": "expanded"}
        or plan.get("request_signature") != work_page_params(start, countries, "*")
        or set(expected) != {str(year) for year in range(start, end + 1)}
    ):
        raise OpenAlexError("The authenticated preflight does not match the configured study.")
    if sensitivity and not (CACHE / f"checkpoint_{start}.sqlite3").exists():
        remaining = Decimal(str(allowance["daily_remaining_usd"]))
        estimate = Decimal(plan["estimated_list_usage_usd"])
        if remaining - estimate < RESERVE:
            raise OpenAlexError("The extension estimate would cross the daily free allowance reserve.")
    manifest = {
        "preflight_generated_at_utc": plan["generated_at_utc"],
        "starting_daily_remaining_usd": allowance["daily_remaining_usd"],
        "state": "in_progress",
        "partitions": {},
    }
    manifest_path = REPORTS / f"extraction_manifest{suffix}.json"
    write_json(manifest_path, manifest)
    for year in range(start, end + 1):
        with closing(open_checkpoint(CACHE / f"checkpoint_{year}.sqlite3")) as database:
            count, pages = collect_year(
                database, client, year, countries, expected[str(year)], plan["grouped_count_retrieved_at_utc"]
            )
            filename, digest = export_partition(database, year)
            hydrated = database.execute(
                "SELECT COUNT(*) FROM works WHERE json_extract(item, '$.authorships_hydrated') = 1"
            ).fetchone()[0]
        manifest["partitions"][year] = {
            "records": count, "list_pages": pages, "hydrated_authorships": hydrated,
            "filename": filename, "uncompressed_sha256": digest,
        }
        write_json(manifest_path, manifest)
        print(f"{year}: verified {count:,} distinct works.", flush=True)
    manifest["state"] = "complete"
    manifest["finished_at_utc"] = utc_now()
    write_json(manifest_path, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--extension", action="store_true", help="Collect the sensitivity year only.")
    args = parser.parse_args()
    try:
        with exclusive_run(), OpenAlex() as client:
            run(client, sensitivity=args.extension)
    except OpenAlexError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
