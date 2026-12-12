"""Assemble publication tables and replay the verified eligibility correction."""

import csv
import hashlib
import json

from analyze_phase3 import (
    CATEGORIES, checked_panel, peer_comparisons, read_csv, regions_and_tests, statistical_results, summarize,
)
from openalex import ROOT, write_json

TABLES = ROOT / "outputs/tables"
FINAL = TABLES / "final"
REPORTS = ROOT / "outputs/reports"
ROBUST = TABLES / "phase4"
CORRECTIONS = ROBUST / "publisher_exclusion_impact.csv"

TABLE_FILES = {
    "01_baseline_and_peers": "Country selection, baseline characteristics and closest screened peer",
    "02_publication_growth": "Annual endpoint growth, global share and population-adjusted output",
    "03_ai_specialization": "Pooled national AI share and relative specialization",
    "04_collaboration": "Domestic and international affiliations by country and period",
    "05_first_author_leadership": "Inclusive and exclusive local first authorship",
    "06_statistical_comparisons": "Exploratory cross-country comparisons and effect estimates",
    "07_robustness": "Sensitivity of the results across the four African countries",
    "08_data_completeness": "Coverage, eligibility checks, duplicates and missing affiliations",
}


def table(name, rows):
    path = FINAL / f"{name}.csv"
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def final_panel():
    rows = checked_panel()
    correction = {(r["scope"], int(r["year"])): r for r in read_csv(CORRECTIONS)}
    for row in rows:
        year = row["year"]
        national = correction.get((row["country"], year), {})
        world = correction.get(("world", year), {})
        for source, suffix in ((national, "_api"), (world, "_world_api")):
            for key, value in source.items():
                if not key.endswith("_removed"):
                    continue
                field = key.removesuffix("_removed") + suffix
                if int(value):
                    row[field] = int(row[field]) - int(value)
        if row["primary_ai_publications_api"] != int(row["ai_primary_local"]):
            raise ValueError("The approved correction intersects the primary work-level numerator.")
    return rows, correction


def pick(records, keys):
    return [{key: value[key] for key in keys} for value in records]


def endpoints(annual, changes):
    index = {(r["country"], r["year"]): r for r in annual}
    result = []
    for row in changes:
        country = row["country"]
        data = {k: row[k] for k in ("country", "country_name", "region", "ai_gain_2016_2024", "ai_total_growth_pct", "ai_cagr_pct")}
        for year in (2016, 2024):
            for key in ("ai_works", "fractional_ai_works", "world_ai_share_pct", "ai_per_million"):
                data[f"{key}_{year}"] = index[country, year][key]
        result.append(data)
    return result


def statistics(annual, changes, comparisons):
    associations, convergence, models = statistical_results(annual, changes)
    rows = []
    def append(method, outcome, sample, estimate, low=None, high=None, p=None, unit=""):
        rows.append({
            "method": method, "outcome_or_contrast": outcome, "country_count": sample,
            "estimate": estimate, "unit": unit, "reference_interval_low": low,
            "reference_interval_high": high, "unadjusted_reference_p": p,
        })
    for row in comparisons:
        outcome = row["measure"]
        unit = "index points" if "relative_specialization" in outcome else "percentage points"
        append("country mean difference", f"Africa minus {row['comparison_region']} | {outcome}",
               row["african_countries"] + row["comparison_countries"], row["africa_minus_comparison"],
               p=row["two_sided_permutation_reference_p"], unit=unit)
    for r in associations:
        append("country-level Spearman", f"{r['x']} vs {r['y']}", r["countries"], r["spearman_rho"],
               r["ci_low"], r["ci_high"], r["permutation_p"], "rank correlation")
    for r in models:
        append("annual country and year fixed effects; country-cluster jackknife",
               f"Africa minus comparison annual slope | {r['outcome']}", r["countries"],
               r["africa_minus_comparison_slope_per_year"], r["ci_low"], r["ci_high"], unit="percentage points per year")
    append("beta convergence", "change in log specialization against early log level", convergence["countries"],
           convergence["beta_log_change_slope"], convergence["beta_ci_low"], convergence["beta_ci_high"], unit="slope")
    append("sigma convergence", "change in cross-country spread of log specialization", convergence["countries"],
           convergence["change_sd_log_specialization"], convergence["change_sd_ci_low"], convergence["change_sd_ci_high"],
           unit="log standard deviation points")
    return rows


def robustness():
    source = read_csv(ROBUST / "regional_sensitivity.csv")
    grouped = {}
    metrics = {
        "endpoint_ai_cagr_pct": "african_mean_ai_cagr_pct",
        "change_national_ai_share_pct": "african_mean_change_in_national_ai_share_pp",
        "change_relative_ai_specialization": "african_mean_change_in_relative_ai_specialization",
        "change_domestic_pct": "african_mean_change_in_domestic_share_pp",
        "change_south_south_pct": "african_mean_change_in_south_south_share_pp",
        "change_north_south_pct": "african_mean_change_in_north_south_share_pp",
        "change_local_first_pct": "african_mean_change_in_local_first_share_pp",
    }
    for row in source:
        if row["measure"] in metrics:
            destination = grouped.setdefault(row["scenario"], {"scenario": row["scenario"]})
            destination[metrics[row["measure"]]] = row["african_mean"]
            if row["measure"] == "change_local_first_pct":
                destination["african_countries_with_local_first_decline"] = row["african_negative"]
    fractional = [r for r in read_csv(ROBUST / "fractional_specialization.csv") if r["country"] in {"EG", "KE", "NG", "ZA"}]
    for k, source_name in (
        ("african_mean_change_in_national_ai_share_pp", "change_fractional_ai_share_pp"),
        ("african_mean_change_in_relative_ai_specialization", "change_relative_fractional_specialization"),
    ):
        grouped["fractional"][k] = sum(float(r[source_name]) for r in fractional) / len(fractional)
    header = ["scenario", *metrics.values(), "african_countries_with_local_first_decline"]
    return [{key: row.get(key) for key in header} for row in grouped.values()]


def completeness(verification, correction):
    baseline = verification["primary"]
    extension = verification["extension"]
    summaries = []
    dropped = sum(int(c["total_publications_removed"]) for (country, _), c in correction.items() if country == "world")
    removed_links = sum(int(c["expanded_ai_publications_removed"]) for (country, _), c in correction.items() if country != "world")
    for label, data, excluded, lost_links in (
        ("2016-2024", baseline, dropped, removed_links), ("2025 sensitivity only", extension, 0, 0)
    ):
        pub = data["publications"]
        auth = data["authorships"]
        links = data["publication_country"]
        summaries.append({
            "period": label, "country_year_rows": data["country_year_rows"],
            "frozen_expanded_work_ids": pub["works"],
            "duplicate_openalex_ids": pub["works"] - pub["distinct_ids"],
            "publisher_verified_abstracts_excluded_from_final_counts": excluded,
            "eligible_expanded_work_ids_after_targeted_correction": pub["works"] - excluded,
            "frozen_primary_ai_work_ids": pub["primary_ai_works"],
            "frozen_expanded_country_work_links": links["rows"],
            "expanded_country_work_links_after_targeted_correction": links["rows"] - lost_links,
            "frozen_authorship_rows": auth["rows"], "frozen_authorships_missing_country": auth["country_missing"],
            "frozen_works_missing_a_byline_country": pub["works_with_country_missing_for_byline_author"],
            "frozen_works_missing_first_country": pub["works_with_unknown_first_author_country"],
            "frozen_works_missing_doi": pub["missing_doi"],
            "initially_truncated_works": pub["initially_truncated"], "unresolved_truncation": pub["unresolved_truncation"],
            "frozen_confirmed_cross_border_country_work_links": links["confirmed_cross_border_coauthorship"],
            "frozen_confirmed_links_missing_inclusive_first_status": links["confirmed_cross_border_missing_inclusive_first_author"],
            **{f"wb_missing_{key}": value for key, value in data["world_bank_missing_country_years"].items()},
        })
    return summaries


def build_tables():
    FINAL.mkdir(parents=True, exist_ok=True)
    panel, correction = final_panel()
    annual, pooled, changes = summarize(panel)
    profiles, _, matched = peer_comparisons(panel, changes)
    regions, comparisons = regions_and_tests(pooled, changes)
    peers = {r["african_country"]: r for r in matched if r["comparison_pool"] == "All comparison regions"}
    baseline = [{
        **row, "closest_same_income_peer": peers.get(row["country"], {}).get("peer_country_name"),
        "peer_standardized_distance": peers.get(row["country"], {}).get("rms_z_gap"),
    } for row in profiles]
    portfolio = ("country", "country_name", "region", "period")
    leadership_cols = [
        f"{kind}_leadership_pct" if key == "rate" else f"local_first_{kind}_{key}"
        for kind in ("inclusive", "exclusive") for key in ("numerator", "denominator", "rate")
    ]
    quality = json.loads((REPORTS / "phase2_data_quality.json").read_text())
    tables = {
        "01_baseline_and_peers": baseline,
        "02_publication_growth": endpoints(annual, changes),
        "03_ai_specialization": pick(pooled, (*portfolio, "ai_works", "national_works", "world_ai_works",
            "world_works", "ai_national_share_pct", "ai_world_benchmark_share_pct", "relative_specialization")),
        "04_collaboration": pick(pooled, (*portfolio, "ai_works", *CATEGORIES, *(f"{c}_pct" for c in CATEGORIES),
            "international_affiliations", "confirmed_cross_border", "mixed_north_south", "single_author_multinational_only")),
        "05_first_author_leadership": pick(pooled, (*portfolio, "confirmed_cross_border", *leadership_cols)),
        "06_statistical_comparisons": statistics(annual, changes, comparisons),
        "07_robustness": robustness(),
        "08_data_completeness": completeness(quality, correction),
    }
    for name, rows in tables.items():
        table(name, rows)
    for name, rows in (
        ("support_annual_metrics", annual), ("support_pooled_period_metrics", pooled),
        ("support_country_changes", changes), ("support_regional_period_summary", regions),
        ("support_peer_comparisons", matched),
    ):
        table(name, rows)
    write_json(REPORTS / "phase5_run_manifest.json", {
        "analysis_years": [2016, 2024], "extension_status": "2025 sensitivity only", "cash_spent_usd": 0,
        "new_openalex_requests": 0, "primary_ai_numerators_changed_by_abstract_correction": False,
        "confirmed_abstracts_excluded": sum(
            int(r["total_publications_removed"]) for (country, _), r in correction.items() if country == "world"
        ),
        "correction_sha256": hashlib.sha256(CORRECTIONS.read_bytes()).hexdigest(),
        "table_rows": {name: len(rows) for name, rows in tables.items()},
        "table_sha256": {
            name: hashlib.sha256((FINAL / f"{name}.csv").read_bytes()).hexdigest()
            for name in TABLE_FILES
        },
        "figure_formats": ["svg", "pdf", "png"],
    })
    print(f"Built {len(tables)} final research tables and 5 supporting tables.")
    return annual, pooled, changes


if __name__ == "__main__":
    build_tables()
