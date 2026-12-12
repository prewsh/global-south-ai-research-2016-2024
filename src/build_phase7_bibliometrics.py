"""Collect or replay expanded OpenAlex aggregates and eligibility corrections."""

import argparse
import json
import time
from collections import Counter
from decimal import Decimal
from fractions import Fraction

from build_phase6_baseline import STUDY, read_csv, sha256, write_csv
from collect_phase7_fields import DATA, FIELD_MANIFEST, PAGE_SIZE, YEARS, country_filter, load_fields, scopes
from openalex import (
    CONFIG, RESERVE, ROOT, OpenAlex, OpenAlexError, exclusive_run, fractional_total, parse_country_buckets,
    read_works_cache, unpack_year_counts, utc_now, work_filter, write_json,
)

MANIFEST = DATA / "openalex_aggregate_queries.json"
REPORTS = ROOT / "outputs/reports"
PROCESSED = ROOT / "data/processed"
EXCLUSIONS = ROOT / "data/validation/publisher_confirmed_exclusions.csv"
ARCHIVE_YEARS = range(2016, 2025)
METRICS = {
    "science": (None, None),
    "ai": ("primary", None),
    "strict_ai": ("strict", None),
    "articles": (None, ["article"]),
    "ai_articles": ("primary", ["article"]),
}
SENTINELS = ("world", "KE", "ID")
ANNUAL_VARIANTS = tuple(metric for metric in METRICS if metric != "science")
AI_SUBFIELD = str(CONFIG["ai_subfields"]["artificial_intelligence"])
GROUP = "publication_year"
HISTOGRAM = "countries_distinct_count"


def annual_params(scope, years, metric, *, attributable=False):
    ai, types = METRICS[metric]
    rule = work_filter(years.start, years.stop - 1, country_filter(scope), ai=ai, types=types)
    if attributable:
        rule += ",countries_distinct_count:>0"
    return {"filter": rule, "group_by": GROUP, "per_page": PAGE_SIZE}


def key(params):
    return tuple(sorted(params.items()))


class QueryRecord:
    def __init__(self, client=None, archived=()):
        self.client = client
        self.records = {key(row["parameters"]): row for row in archived}

    def __call__(self, params):
        identity = key(params)
        if identity not in self.records:
            if self.client is None:
                raise ValueError(f"Missing frozen Phase 7 query: {params}")
            cached = read_works_cache(params, authenticated=True) is not None
            entry = self.client.works(params)
            response = entry["response"]
            summary = {
                name: response["meta"][name]
                for name in ("count", "next_cursor", "timed_out", "groups_count")
                if name in response["meta"]
            }
            result = {"meta": summary}
            if "group_by" in params:
                result["group_by"] = response["group_by"]
            else:
                result["results"] = [{
                    **{field: item[field] for field in (
                        "id", "publication_year", "type", "is_retracted", "countries_distinct_count",
                    )},
                    "countries": sorted({code for au in item["authorships"] for code in au["countries"]}),
                    "primary_field": item["primary_topic"]["field"]["id"].rsplit("/", 1)[-1]
                    if item["primary_topic"] else "unknown",
                    "primary_subfield": item["primary_topic"]["subfield"]["id"].rsplit("/", 1)[-1]
                    if item["primary_topic"] else None,
                    "subfields": sorted({topic["subfield"]["id"].rsplit("/", 1)[-1] for topic in item["topics"]}),
                } for item in response["results"]]
            self.records[identity] = {
                "parameters": params, "retrieved_at_utc": entry["retrieved_at_utc"],
                "cache_hit": cached, "response": result,
            }
        return self.records[identity]["response"]


def archive_years(query, years, params, *, source):
    if query["parameters"] != params:
        raise ValueError(f"Archived filter mismatch in {source}.")
    values = {int(year): count for year, count in query["count_by_year"].items()}
    if (set(values) != set(years) or any(type(value) is not int or value < 0 for value in values.values())
            or ("total_records" in query and sum(values.values()) != query["total_records"])):
        raise ValueError(f"Invalid archived annual series in {source}.")
    return values


def archived_inputs():
    scout = REPORTS / "openalex_scout_counts.json"
    supplemental = REPORTS / "openalex_supplementary_counts.json"
    fractional = REPORTS / "phase4_fractional_query_manifest.json"
    baseline_2015 = PROCESSED / "baseline_publication_counts.csv"
    baseline = ROOT / "data/phase6/baseline_country_year.csv"
    sources = [scout, supplemental, fractional, baseline, baseline_2015, EXCLUSIONS, FIELD_MANIFEST]
    annual_archive = {}
    for path, column in ((scout, "queries"), (supplemental, "additional_grouped_queries")):
        for query in json.loads(path.read_text())[column]:
            identity = key(query["parameters"])
            if identity in annual_archive:
                raise ValueError("Duplicate archived annual query.")
            annual_archive[identity] = query
    fractional_raw = json.loads(fractional.read_text())
    fractional_archive = {key(row["parameters"]): row for row in fractional_raw["grouped_country"]}
    if len(fractional_archive) != len(fractional_raw["grouped_country"]):
        raise ValueError("Duplicate archived fractional query.")
    older_science = {
        (row["iso2"], int(row["year"])): int(row["scientific_publications"])
        for row in read_csv(baseline)
    }
    older_science.update({
        (row["country"], 2015): int(row["total_publications"])
        for row in read_csv(baseline_2015) if row["year"] == "2015" and row["country"] in scopes()
    })
    return annual_archive, fractional_archive, fractional_raw["grouped_world"], older_science, {
        str(path.relative_to(ROOT)): sha256(path) for path in sources
    }


def annual_counts(query, params, years):
    return unpack_year_counts({"response": query(params)}, years)


def receive_annual(query, archive, field_totals, older_science):
    outputs = {}
    anchor = {}
    for scope in scopes():
        for metric in METRICS:
            years_in_archive = range(2016, 2026) if metric in ("strict_ai", "articles", "ai_articles") else ARCHIVE_YEARS
            params = annual_params(scope, years_in_archive, metric)
            source = archive.get(key(params))
            if source:
                anchor[scope, metric] = archive_years(source, years_in_archive, params, source="archive")
    drift = []
    refresh_metrics = set()
    for scope in SENTINELS:
        for metric in ANNUAL_VARIANTS:
            fresh = annual_counts(query, annual_params(scope, YEARS, metric), YEARS)
            drift.extend({
                "scope": scope, "year": year, "metric": metric,
                "archived": anchor[scope, metric][year], "current": fresh[year],
            } for year in ARCHIVE_YEARS)
            if any(fresh[year] != anchor[scope, metric][year] for year in ARCHIVE_YEARS):
                refresh_metrics.add(metric)
            outputs[scope, metric] = fresh
    for (scope, metric), fresh in outputs.items():
        outputs[scope, metric] = {
            year: (value, "verified_archive" if year in ARCHIVE_YEARS and metric not in refresh_metrics
                   else "phase7_grouped")
            for year, value in fresh.items()
        }
    for scope in scopes():
        science = {}
        for year in YEARS:
            live = field_totals[scope, year]
            archived = older_science.get((scope, year), anchor.get((scope, "science"), {}).get(year))
            if archived is None:
                science[year] = (live, "phase7_field_total")
            else:
                drift.append({"scope": scope, "year": year, "metric": "science",
                              "archived": archived, "current": live})
                science[year] = (live, "verified_archive" if live == archived else "phase7_field_total")
        outputs[scope, "science"] = science
        for metric in ANNUAL_VARIANTS:
            if (scope, metric) in outputs:
                continue
            old = anchor.get((scope, metric))
            years = YEARS if old is None or metric in refresh_metrics else range(YEARS.start, ARCHIVE_YEARS.start)
            values = annual_counts(query, annual_params(scope, years, metric), years)
            series = {year: (value, "phase7_grouped") for year, value in values.items()}
            if old and years != YEARS:
                series.update({year: (old[year], "verified_archive") for year in ARCHIVE_YEARS})
            outputs[scope, metric] = series
    return outputs, drift, sorted(refresh_metrics)


def nested_buckets(response, years):
    if response["meta"].get("next_cursor"):
        raise OpenAlexError("Incomplete grouped year and affiliation-country response.")
    totals = unpack_year_counts({"response": response}, years)
    result = {year: {} for year in years}
    for group in response["group_by"]:
        year = int(group["key"])
        result[year] = parse_country_buckets({
            "meta": {"count": totals[year]}, "group_by": group["groups"],
        })
    return result


def check_fractional(query, archive, archived_world, annual):
    country_histograms = {}
    audit = Counter()
    world_rows = {}
    for metric in ("science", "ai"):
        archived_params = annual_params("world", ARCHIVE_YEARS, metric, attributable=True)
        old = archive_years(
            archived_world["all" if metric == "science" else "primary"],
            ARCHIVE_YEARS, archived_params, source="affiliation-attributable world",
        )
        # A changed whole-count universe warrants collecting its corresponding world denominator.
        source_is_frozen = all(annual["world", metric][year][1] == "verified_archive"
                               for year in ARCHIVE_YEARS)
        years = range(YEARS.start, ARCHIVE_YEARS.start) if source_is_frozen else YEARS
        current = annual_counts(query, annual_params("world", years, metric, attributable=True), years)
        world_rows[metric] = (old if source_is_frozen else {}) | current
        for scope in scopes()[:-1]:
            missing = []
            for year in YEARS:
                params = {**annual_params(scope, range(year, year + 1), metric), "group_by": HISTOGRAM}
                archived = archive.get(key(params))
                counts = {int(k): v for k, v in archived["count_by_distinct_country_count"].items()} if archived else {}
                total = annual[scope, metric][year][0]
                if archived is not None and sum(counts.values()) == total:
                    if any(k <= 0 or type(v) is not int or v <= 0 for k, v in counts.items()):
                        raise ValueError("Invalid archived fractional bucket.")
                    country_histograms[scope, year, metric] = counts
                    audit["archived_country_histograms_reused"] += 1
                else:
                    missing.append(year)
            if not missing:
                continue
            years = range(min(missing), max(missing) + 1)
            params = {**annual_params(scope, years, metric), "group_by": f"{GROUP},{HISTOGRAM}"}
            response = query(params)
            try:
                current = nested_buckets(response, years)
            except OpenAlexError:
                current = {}
            for year in missing:
                if year in current:
                    counts = current[year]
                else:
                    params = {**annual_params(scope, range(year, year + 1), metric), "group_by": HISTOGRAM}
                    counts = parse_country_buckets(query(params))
                expected = annual[scope, metric][year][0]
                if sum(counts.values()) != expected:
                    raise OpenAlexError(f"Fractional histogram and whole count differ: {scope} {year} {metric}.")
                country_histograms[scope, year, metric] = counts
                audit["phase7_country_histograms"] += 1
    return country_histograms, world_rows, dict(audit)


def verified_exclusions(query):
    evidence = []
    for row in read_csv(EXCLUSIONS):
        work_id = row["work_id"]
        params = {
            "filter": f"openalex:{work_id.rsplit('/', 1)[-1]}", "per_page": 1,
            "select": "id,publication_year,type,is_retracted,authorships,countries_distinct_count,primary_topic,topics",
        }
        result = query(params)
        if result["meta"].get("timed_out") or result["meta"]["count"] != len(result["results"]):
            raise ValueError(f"Incomplete live eligibility evidence for {work_id}")
        actual = next(iter(result["results"]), None)
        if actual is None:
            continue
        if actual["id"] != work_id:
            raise ValueError(f"Work ID mismatch for {work_id}")
        if actual["type"] in METRICS_ELIGIBLE and not actual["is_retracted"] and actual["publication_year"] in YEARS:
            if len(actual["countries"]) != actual["countries_distinct_count"]:
                raise ValueError(f"Inconsistent affiliation-country evidence for {work_id}")
            evidence.append({**actual, "publisher_evidence_url": row["record_evidence_url"]})
    return evidence


METRICS_ELIGIBLE = tuple(CONFIG["publication_types"])
EXCLUSION_COLUMNS = [
    "work_id", "scope", "year", "api_type", "primary_field_id", "recorded_affiliation_countries",
    *[f"excluded_from_{metric}" for metric in METRICS], "fractional_science_credit_removed",
    "publisher_evidence_url",
]


def output_tables(annual, fields, histograms, world_fractional, exclusions):
    corrections = Counter()
    fractions = Counter()
    field_corrections = Counter()
    ledger = []
    for item in exclusions:
        primary_ai = AI_SUBFIELD in item["subfields"]
        in_article_set = item["type"] == "article"
        applies = {"science": True, "ai": primary_ai, "strict_ai": item["primary_subfield"] == AI_SUBFIELD,
                   "articles": in_article_set, "ai_articles": in_article_set and primary_ai}
        year = item["publication_year"]
        for scope in ("world", *[code for code in item["countries"] if code in scopes()]):
            field_corrections[scope, year, item["primary_field"]] += 1
            for metric, include in applies.items():
                if include:
                    corrections[scope, year, metric] += 1
            n = item["countries_distinct_count"]
            if n:
                credit = Fraction(1, 1 if scope == "world" else n)
                fractions[scope, year, "science"] += credit
                if primary_ai:
                    fractions[scope, year, "ai"] += credit
            ledger.append({
                "work_id": item["id"], "scope": scope, "year": year, "api_type": item["type"],
                "primary_field_id": item["primary_field"], "recorded_affiliation_countries": n,
                **{f"excluded_from_{metric}": int(include) for metric, include in applies.items()},
                "fractional_science_credit_removed": float(credit) if n else 0,
                "publisher_evidence_url": item["publisher_evidence_url"],
            })

    whole, field_rows, fractional = [], [], []
    for scope in scopes():
        for year in YEARS:
            period = "primary" if year in STUDY else "baseline"
            row = {"scope": scope, "year": year, "period": period}
            record = fields["queries"][f"{scope}:{year}"]
            for field, name in fields["field_names"].items():
                raw = record["fields"].get(field, 0)
                adjusted = raw - field_corrections[scope, year, field]
                if adjusted < 0:
                    raise ValueError("A publisher exclusion exceeded its field bucket.")
                field_rows.append({
                    **row, "field_id": field, "field_name": "Unclassified" if field == "unknown" else name,
                    "api_count": raw, "scientific_publications": adjusted,
                })
            final = {}
            for metric in METRICS:
                count, source = annual[scope, metric][year]
                value = count - corrections[scope, year, metric]
                if value < 0:
                    raise ValueError("A publisher exclusion exceeded its annual count.")
                final[metric] = value
                row |= {f"{metric}_publications": value, f"{metric}_source": source,
                        f"{metric}_publisher_exclusions": corrections[scope, year, metric]}
            if (sum(field["scientific_publications"] for field in field_rows[-len(fields["field_names"]):])
                    != final["science"] or final["ai"] > final["science"] or final["articles"] > final["science"]
                    or final["strict_ai"] > final["ai"]
                    or final["ai_articles"] > min(final["ai"], final["articles"])):
                raise ValueError(f"Field, AI or work-type totals fail reconciliation: {scope} {year}")
            whole.append(row)
            fractions_row = {k: row[k] for k in ("scope", "year", "period")}
            for metric in ("science", "ai"):
                raw = (world_fractional[metric][year] if scope == "world"
                       else fractional_total(histograms[scope, year, metric]))
                adjusted = raw - fractions[scope, year, metric]
                if not 0 <= adjusted <= final[metric]:
                    raise ValueError(f"Fractional count exceeds the eligible whole count: {scope} {year}")
                fractions_row[f"fractional_{metric}_publications"] = float(adjusted)
            if fractions_row["fractional_ai_publications"] > fractions_row["fractional_science_publications"]:
                raise ValueError("Fractional AI exceeds fractional science.")
            fractional.append(fractions_row)
    return {"openalex_annual_counts": whole, "openalex_field_counts": field_rows,
            "openalex_fractional_counts": fractional, "publisher_exclusion_ledger": ledger}


def prepare(query):
    fields = load_fields()
    old_annual, old_fractional, old_world, baseline, source_hashes = archived_inputs()
    totals = {(scope, year): fields["queries"][f"{scope}:{year}"]["count"] for scope in scopes() for year in YEARS}
    annual, drift, refreshed_metrics = receive_annual(query, old_annual, totals, baseline)
    print("Checked annual series and archived overlaps.", flush=True)
    histories, world_fractional, fractional_audit = check_fractional(query, old_fractional, old_world, annual)
    tables = output_tables(annual, fields, histories, world_fractional, verified_exclusions(query))
    return tables, drift, source_hashes, refreshed_metrics, fractional_audit


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    if parser.parse_args().collect:
        with exclusive_run(), OpenAlex() as client:
            before, unit_cost = client.allowance()
            # Each country and metric can require a nested request and up to 13 fallback buckets.
            upper = len(scopes()) * 4 + 2 + (len(scopes()) - 1) * 2 * (1 + len(YEARS)) + 2
            estimate = upper * unit_cost
            if Decimal(str(before["daily_remaining_usd"])) - estimate < RESERVE:
                raise OpenAlexError("Verify sufficient free allowance for the annual and fractional collection.")
            print(f"Annual and fractional preflight: up to {upper} successful requests, ${estimate} at list price.", flush=True)
            start = time.monotonic()
            query = QueryRecord(client)
            tables, drift, hashes, metrics, fractional_audit = prepare(query)
            after, _ = client.allowance()
            records = list(query.records.values())
            new = sum(not row["cache_hit"] for row in records)
            field_stage = load_fields()
            after_fields = sum(row["retrieved_at_utc"] > field_stage["completed_at_utc"] for row in records)
            write_json(MANIFEST, {
                "completed_at_utc": utc_now(), "budget_before": before, "budget_after": after,
                "maximum_list_calls_planned": upper, "maximum_nominal_usage_usd": str(estimate),
                "new_successful_requests_in_this_invocation": new, "cache_hits": len(records) - new,
                "confirmed_requests_after_field_collection": after_fields,
                "field_stage_closing_allowance": field_stage["budget_after"],

                "nominal_usage_usd": str(unit_cost * new), "cash_spent_usd": 0,
                "elapsed_seconds": round(time.monotonic() - start, 2),
                "archive_and_field_source_sha256": hashes, "metrics_recollected_on_drift": metrics,
                "fractional_coverage": fractional_audit, "grouped_queries": records,
            })
    else:
        manifest = json.loads(MANIFEST.read_text())
        query = QueryRecord(archived=manifest["grouped_queries"])
        tables, drift, hashes, metrics, fractional_audit = prepare(query)
        if (hashes != manifest["archive_and_field_source_sha256"] or metrics != manifest["metrics_recollected_on_drift"]
                or fractional_audit != manifest["fractional_coverage"]):
            raise ValueError("Phase 7 archived sources or query coverage have changed.")
    tables["openalex_archive_reconciliation"] = drift
    for name, rows in tables.items():
        columns = EXCLUSION_COLUMNS if name == "publisher_exclusion_ledger" else None
        write_csv(DATA / f"{name}.csv", rows, columns)
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
