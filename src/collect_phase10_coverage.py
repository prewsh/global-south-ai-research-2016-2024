"""Collect and replay the bounded OpenAlex publication-coverage investigation."""

import argparse
import gzip
import json
from collections import Counter, defaultdict
from decimal import Decimal
from math import ceil

from build_phase6_baseline import COUNTRIES, STUDY, read_csv, sha256, write_csv
from openalex import (
    RESERVE, ROOT, OpenAlex, OpenAlexError, exclusive_run, read_endpoint_cache,
    unpack_year_counts, utc_now, work_filter, write_json,
)

DATA = ROOT / "data/phase10/coverage"
RECEIPTS = DATA / "coverage_queries.json.gz"
BUDGET = DATA / "coverage_budget.json"
PANEL = ROOT / "data/phase8/panel_2015_2024.csv"
SOURCE_GROUP = "primary_location.source.id"
HOST_GROUP = "primary_location.source.host_organization"
YEAR = "publication_year"
TOP = 100
BATCH = 50
METADATA_FIELDS = ("id", "display_name", "country_code", "type", "host_organization",
                   "host_organization_name", "created_date")


def identity(path, params):
    return json.dumps([path, params], sort_keys=True, separators=(",", ":"))


def query_result(entry, params):
    response = entry["response"]
    result = {"count": response["meta"]["count"], "timed_out": response["meta"].get("timed_out", False)}
    if "group_by" in params:
        def reduce(group):
            value = [group["key"], group["key_display_name"], group["count"]]
            if "groups" in group:
                value.append([reduce(child) for child in group["groups"]])
            return value
        result["groups"] = [reduce(group) for group in response["group_by"]]
    else:
        result["results"] = response["results"]
    return result


class Recorder:
    def __init__(self, client=None, archive=None):
        self.client = client
        self.archive = archive if archive is not None else {}
        self.new_calls = 0
        self.cache_hits = 0

    def __call__(self, params, path="/works"):
        key = identity(path, params)
        if key not in self.archive:
            if self.client is None:
                raise ValueError(f"Missing frozen coverage query for {params}")
            cached = read_endpoint_cache(path, params, authenticated=True)
            entry = self.client.works(params) if path == "/works" else self.client.sources(params)
            self.new_calls += cached is None
            self.cache_hits += cached is not None
            self.archive[key] = {
                "retrieved_at_utc": entry["retrieved_at_utc"], **query_result(entry, params),
            }
        result = self.archive[key]
        if result["timed_out"]:
            raise ValueError(f"Timed-out coverage query: {params}")
        return result


def params(rule, grouping):
    return {"filter": rule, "group_by": grouping, "per_page": TOP}


def group_code(key):
    return key.rsplit("/", 1)[-1]


def nested_years(result, *, exhaustive=False):
    total = {}
    pieces = {}
    for year_key, _, count, *children in result["groups"]:
        year = int(year_key)
        if year not in STUDY or year in total or type(count) is not int or count < 0:
            raise ValueError("Invalid year group in the source investigation.")
        groups = children[0] if children else []
        seen = {}
        for key, label, value in groups:
            code = group_code(key)
            if code in seen or type(value) is not int or value < 1:
                raise ValueError("Duplicate or invalid source grouping bucket.")
            seen[code] = (label, value)
        subtotal = sum(value for _, value in seen.values())
        if subtotal > count or (exhaustive and subtotal != count):
            raise ValueError("Grouped source counts failed to reconcile.")
        total[year] = count
        pieces[year] = seen
    if sum(total.values()) != result["count"]:
        raise ValueError("Annual totals disagree with the OpenAlex source response.")
    return {year: total.get(year, 0) for year in STUDY}, {year: pieces.get(year, {}) for year in STUDY}


def batch(values, n):
    return [values[i:i + n] for i in range(0, len(values), n)]


def year_counts(query, rule):
    result = query(params(rule, YEAR))
    response = {"meta": {"count": result["count"]},
                "group_by": [{"key": row[0], "count": row[2]} for row in result["groups"]]}
    return unpack_year_counts({"response": response}, STUDY)


def metadata_for(query, ids):
    metadata = {}
    for group in batch(sorted(ids), TOP):
        query_params = {
            "filter": "openalex:" + "|".join(group), "per_page": TOP, "select": ",".join(METADATA_FIELDS),
        }
        result = query(query_params, "/sources")
        rows = result["results"]
        codes = [group_code(record["id"]) for record in rows]
        if len(rows) != result["count"] or len(set(codes)) != len(codes) or set(codes) - set(group):
            raise ValueError("Unexpected source IDs or truncated venue metadata.")
        metadata.update(zip(codes, rows))
    return metadata


def exclusion_evidence():
    phase7 = json.loads((ROOT / "data/phase7/openalex_aggregate_queries.json").read_text())
    return [row for query in phase7["grouped_queries"] for row in query["response"].get("results", [])]


def build_coverage(query):
    codes = [row["iso2"] for row in read_csv(COUNTRIES)]
    expected_panel = {(r["iso2"], int(r["year"])): r for r in read_csv(PANEL)}
    exclusions = read_csv(ROOT / "data/phase7/publisher_exclusion_ledger.csv")
    evidence = {row["id"]: row for row in exclusion_evidence()}
    exclusion_groups = defaultdict(list)
    for row in exclusions:
        code = row["scope"]
        if code not in codes:
            continue
        work_id = row["work_id"]
        item = evidence[work_id]
        # The original extraction retained affiliation and classification data.
        # Fetch only current primary source metadata for these known IDs.
        recent = query({"filter": "openalex:" + group_code(work_id), "per_page": 1,
                        "select": "id,primary_location,institutions_distinct_count"})
        matches = recent["results"]
        if recent["count"] != 1 or len(matches) != 1 or matches[0]["id"] != work_id:
            raise ValueError("Could not locate a confirmed exclusion in the coverage snapshot.")
        source = (matches[0].get("primary_location") or {}).get("source") or {}
        exclusion_groups[code, int(row["year"])].append((
            group_code(source["id"]) if source.get("id") else "unknown",
            group_code(source["host_organization"]) if source.get("host_organization") else "unknown",
            item["countries_distinct_count"] == 1, matches[0].get("institutions_distinct_count") == 0,
        ))

    venue_counts = {}
    host_counts = {}
    audits = {}
    ids = set()
    disagreements = []
    for code in codes:
        rule = work_filter(STUDY.start, STUDY.stop - 1, [code])
        annual, tops = nested_years(query(params(rule, f"{YEAR},{SOURCE_GROUP}:include_unknown")))
        host_totals, top_hosts = nested_years(query(params(rule, f"{YEAR},{HOST_GROUP}:include_unknown")))
        if annual != host_totals:
            raise ValueError(f"Source and host query bases differ for {code}.")
        no_source = year_counts(query, rule + f",{SOURCE_GROUP}:null")
        domestic_venue = year_counts(query, rule + f",primary_location.source.country_code:{code}")
        solo = year_counts(query, rule + ",countries_distinct_count:1")
        no_institution = year_counts(query, rule + ",institutions_distinct_count:0")

        cohort = {source for rows in tops.values() for source in rows if source != "unknown"}
        if any(not source.startswith("S") for source in cohort):
            raise ValueError("Unrecognized primary source ID in selected cohort.")
        fixed_2015 = tops[STUDY.start].keys() - {"unknown"}
        ids.update(cohort)
        full = {year: {} for year in STUDY}
        for group in batch(sorted(cohort), BATCH):
            _, sections = nested_years(query(params(rule + f",{SOURCE_GROUP}:" + "|".join(group),
                                                    f"{YEAR},{SOURCE_GROUP}")), exhaustive=True)
            for year, entries in sections.items():
                if entries.keys() & full[year].keys() or entries.keys() - set(group):
                    raise ValueError("Unexpected duplicate or new source in the fixed cohort.")
                full[year].update(entries)
        stable = set.intersection(*(set(full[year]) for year in STUDY))
        for year in STUDY:
            picks = tops[year]
            trimmed = top_hosts[year]
            for venue, (_, value) in picks.items():
                expected = no_source[year] if venue == "unknown" else full[year][venue][1]
                if expected != value:
                    disagreements.append({
                        "iso2": code, "year": year, "source_id": venue,
                        "unrestricted_ranked_group": value, "restricted_or_explicit_count": expected,
                        "difference": expected - value,
                    })
            removed = exclusion_groups[code, year]
            removed_source = Counter(row[0] for row in removed)
            removed_host = Counter(row[1] for row in removed)
            for venue, (name, count) in full[year].items():
                venue_counts[code, year, venue] = (name, count - removed_source[venue],
                                                  venue in stable, venue in fixed_2015, venue in picks)
            for host, (name, count) in trimmed.items():
                host_counts[code, year, host] = (name, count - removed_host[host])
            frozen = int(expected_panel[code, year]["science_publications"])
            adjusted = annual[year] - len(removed)
            no_source_count = no_source[year] - removed_source["unknown"]
            audits[code, year] = {
                "iso2": code, "year": year, "frozen_science": frozen, "live_science": adjusted,
                "live_minus_frozen": adjusted - frozen, "unknown_primary_source": no_source_count,
                "single_recorded_affiliation_country": solo[year] - sum(r[2] for r in removed),
                "no_resolved_institution": no_institution[year] - sum(r[3] for r in removed),
                "domestic_venue_raw": domestic_venue[year],
            }
        if query.client:
            print(f"Prepared coverage queries for {code}: {len(cohort)} tracked venues.", flush=True)

    metadata = metadata_for(query, ids | {item[0] for rows in exclusion_groups.values() for item in rows
                                          if item[0] != "unknown"})
    venues = []
    for (code, year, venue), (name, count, stable, cohort_2015, in_top) in sorted(venue_counts.items()):
        record = metadata.get(venue, {})
        host = record.get("host_organization")
        country = record.get("country_code")
        if count < 0:
            raise ValueError("A publisher adjustment exceeded its venue count.")
        venues.append({
            "iso2": code, "year": year, "source_id": venue, "source_name": record.get("display_name") or name,
            "source_type": record.get("type"), "source_country": country,
            "host_id": group_code(host) if host else None, "host_name": record.get("host_organization_name"),
            "source_index_created_date": record.get("created_date"),
            "publications": count, "observed_in_all_years": stable, "in_2015_top_cohort": cohort_2015,
            "in_year_top_buckets": in_top,
        })

    hosts = [{"iso2": code, "year": year, "host_id": host, "host_name": name, "publications": n}
             for (code, year, host), (name, n) in sorted(host_counts.items())]
    summarized = summarize_coverage(audits, venues, hosts, metadata, exclusion_groups)
    return {
        "venue_country_year": venues, "host_top_buckets": hosts,
        "coverage_annual": summarized, "venue_query_reconciliation": disagreements,
    }


def summarize_coverage(audits, venues, hosts, metadata, exclusion_groups):
    venue_groups = defaultdict(list)
    host_groups = defaultdict(list)
    for item in venues:
        venue_groups[item["iso2"], item["year"]].append(item)
    for item in hosts:
        host_groups[item["iso2"], item["year"]].append(item)
    summarized = []
    for key, record in sorted(audits.items()):
        code, year = key
        rows = venue_groups[key]
        hrows = host_groups[key]
        eligible = record["live_science"]
        known_domestic = record["domestic_venue_raw"] - sum(
            metadata.get(item[0], {}).get("country_code") == code for item in exclusion_groups[key]
        )
        tracked = sum(r["publications"] for r in rows)
        domestic = sum(r["publications"] for r in rows if r["source_country"] == code)
        international = sum(r["publications"] for r in rows if r["source_country"] and r["source_country"] != code)
        stable = [r for r in rows if r["observed_in_all_years"]]
        source_top = sorted((r["publications"] for r in rows if r["in_year_top_buckets"]), reverse=True)
        host_top = sorted((r["publications"] for r in hrows if r["host_id"] != "unknown"), reverse=True)
        if not (0 <= domestic <= known_domestic <= eligible - record["unknown_primary_source"]
                and 0 <= tracked <= eligible - record["unknown_primary_source"]):
            raise ValueError(f"Coverage parts exceed the eligible corpus for {key}.")
        summarized.append({
            **{k: v for k, v in record.items() if k != "domestic_venue_raw"},
            "recorded_domestic_venue_publications": known_domestic,
            "tracked_venue_publications": tracked,
            "tracked_domestic_venue_publications": domestic,
            "tracked_nonlocal_venue_publications": international,
            "tracked_missing_venue_country_publications": tracked - domestic - international,
            "stable_tracked_venue_publications": sum(r["publications"] for r in stable),
            "stable_tracked_journal_publications": sum(r["publications"] for r in stable if r["source_type"] == "journal"),
            "stable_2015_top_venue_publications": sum(r["publications"] for r in stable if r["in_2015_top_cohort"]),
            "top10_named_venue_publications": sum(source_top[:10]),
            "top10_named_host_publications": sum(host_top[:10]),
            "unknown_host_publications_if_ranked": next((r["publications"] for r in hrows if r["host_id"] == "unknown"), None),
        })
    return summarized


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    args = parser.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    if args.collect:
        with exclusive_run(), OpenAlex() as client:
            before, price = client.allowance()
            countries = len(read_csv(COUNTRIES))
            maximum = countries * (6 + ceil(TOP * len(STUDY) / BATCH)) + ceil((countries * TOP * len(STUDY) + 2) / TOP) + 2
            estimate = price * maximum
            if Decimal(str(before["daily_remaining_usd"])) - estimate < RESERVE:
                raise OpenAlexError("The coverage plan would exceed the verified daily free allowance.")
            print(f"Coverage upper bound {maximum} successful calls, up to ${estimate} in free credits.", flush=True)
            recorder = Recorder(client)
            outputs = build_coverage(recorder)
            after, _ = client.allowance()
            temporary = RECEIPTS.with_suffix(".tmp")
            temporary.write_bytes(gzip.compress(json.dumps(recorder.archive, separators=(",", ":")).encode(), mtime=0))
            temporary.replace(RECEIPTS)
            write_json(BUDGET, {
                "completed_at_utc": utc_now(), "maximum_successful_calls": maximum,
                "maximum_estimated_allowance_usd": str(estimate), "budget_before_execution": before,
                "budget_after_execution": after, "network_calls_this_execution": recorder.new_calls,
                "cache_hits_this_execution": recorder.cache_hits, "frozen_queries": len(recorder.archive),
                "normalized_query_receipts_sha256": sha256(RECEIPTS), "cash_spent_usd": 0,
            })
    else:
        expected = json.loads(BUDGET.read_text())
        if sha256(RECEIPTS) != expected["normalized_query_receipts_sha256"]:
            raise ValueError("The coverage query archive has changed.")
        outputs = build_coverage(Recorder(archive=json.loads(gzip.decompress(RECEIPTS.read_bytes()))))
    for name, rows in outputs.items():
        header = ("iso2", "year", "source_id", "unrestricted_ranked_group",
                  "restricted_or_explicit_count", "difference") if name == "venue_query_reconciliation" else None
        write_csv(DATA / f"{name}.csv", rows, header)
        print(f"{name}: {len(rows)} rows.")


if __name__ == "__main__":
    main()
