"""Build all Phase 10 validation results from frozen and replayed source data."""

import json
from collections import Counter
from importlib.metadata import version

from build_phase6_baseline import read_csv, sha256, write_csv
from build_phase8_panel import DATA as PHASE8, number
from openalex import ROOT, write_json
from phase9_descriptives import endpoints
from phase9_models import GDP_DIFFERENCE, GDP_LEVEL, Y_DIFFERENCE, Y_LEVEL
from phase10_benchmarks import compare_external, divergence_sensitivity, income_validation, summarize_benchmarks
from phase10_coverage_analysis import coverage_summaries, field_shift_sensitivity, specialization_sensitivity
from phase10_models import run_sensitivity

DATA = ROOT / "data/phase10"
PHASE9 = ROOT / "data/phase9"
COVERAGE = DATA / "coverage"

NUMERIC_PANEL = (
    "population", "science_publications", "fractional_science_publications", "articles_publications",
    "ai_articles_publications", "ai_publications", "world_ai_publications", "world_ai_articles_publications",
    "world_science_publications", "world_fractional_science_publications", "science_global_share_pct",
    "research_intensity", "real_gdp_per_capita_ppp", "ai_national_share_pct", "ai_relative_specialization",
    "strict_ai_national_share_pct", "strict_ai_relative_specialization", "ai_articles_national_share_pct",
    "ai_articles_relative_specialization", "fractional_ai_national_share_pct", "fractional_ai_relative_specialization",
    "real_gdp_per_capita_ppp_growth_pct", "real_gdp_per_capita_growth", "real_gdp_growth",
    "real_gni_per_capita", "real_gni_per_capita_growth_pct", "rd_expenditure_pct_gdp", "researchers_per_million",
    GDP_LEVEL, GDP_DIFFERENCE, Y_LEVEL, Y_DIFFERENCE, f"{GDP_LEVEL}_lag1", f"{GDP_LEVEL}_lag2",
    f"{GDP_DIFFERENCE}_lag1", f"{GDP_DIFFERENCE}_lag2",
)


def load_panel(name):
    rows = read_csv(PHASE8 / name)
    for r in rows:
        r["year"] = int(r["year"])
        r.update({col: number(r[col]) for col in NUMERIC_PANEL})
    return sorted(rows, key=lambda r: (r["iso2"], r["year"]))


def validated_inputs():
    phase8_path = PHASE8 / "quality_manifest.json"
    phase9_path = PHASE9 / "analysis_manifest.json"
    phase8 = json.loads(phase8_path.read_text())
    phase9 = json.loads(phase9_path.read_text())
    if sha256(phase8_path) != phase9["phase8_manifest_sha256"]:
        raise ValueError("The Phase 8 manifest differs from the Phase 9 input.")
    source_map = {
        PHASE8 / name: phase8["outputs"][name]["sha256"]
        for name in ("panel_2015_2024.csv", "baseline_2012_2014.csv", "extension_2025.csv",
                     "field_panel_2015_2024.csv", "income_transitions.csv")
    }
    for name in ("field_pooled_shares", "model_estimates"):
        path = PHASE9 / f"{name}.csv"
        source_map[path] = phase9["tables"][str(path.relative_to(ROOT))]["sha256"]
    for path, expected in source_map.items():
        if sha256(path) != expected:
            raise ValueError(f"Frozen validation source has changed: {path.relative_to(ROOT)}")
    return [*source_map, phase8_path, phase9_path]


def main():
    inputs = validated_inputs()
    DATA.mkdir(parents=True, exist_ok=True)
    panel = load_panel("panel_2015_2024.csv")
    baseline = load_panel("baseline_2012_2014.csv")
    extension = load_panel("extension_2025.csv")
    endpoint_rows = endpoints(panel)
    fields = read_csv(PHASE8 / "field_panel_2015_2024.csv")
    for row in fields:
        for name in ("year", "field_publications"):
            row[name] = int(row[name])
    coverage = read_csv(COVERAGE / "coverage_annual.csv")
    venues = read_csv(COVERAGE / "venue_country_year.csv")
    for row in coverage:
        row.update({k: number(v, int) for k, v in row.items() if k != "iso2"})
    for row in venues:
        for name in ("year", "publications"):
            row[name] = int(row[name])
    cov_index = {(r["iso2"], r["year"]): r for r in coverage}
    if len(panel) != 180 or len(cov_index) != 180 or cov_index.keys() != {(r["iso2"], r["year"]) for r in panel}:
        raise ValueError("Phase 10 requires the full frozen country-year panel and coverage checks.")
    country_bench, annual_bench = compare_external(panel, baseline)
    divergence = divergence_sensitivity(panel, baseline, extension)
    transitions, incomes = income_validation(panel, endpoint_rows)
    cover, doctypes, field_changes, venue_leaders, host_leaders = coverage_summaries(panel, fields, coverage, venues)
    ai, ai_summary = specialization_sensitivity(panel)
    field_summary = field_shift_sensitivity(read_csv(PHASE9 / "field_pooled_shares.csv"))
    model_results, membership, influence = run_sensitivity(panel, baseline, cov_index)

    outputs = {
        "external_country_validation": country_bench, "external_annual_validation": annual_bench,
        "external_benchmark_summary": summarize_benchmarks(panel, country_bench),
        "divergence_sensitivity": divergence, "income_transition_sensitivity": transitions,
        "baseline_income_sensitivity": incomes, "country_coverage_validation": cover,
        "document_type_annual": doctypes, "field_growth_decomposition": field_changes,
        "leading_venue_growth": venue_leaders, "leading_host_growth": host_leaders,
        "ai_definition_sensitivity": ai, "ai_definition_summary": ai_summary,
        "field_share_sensitivity": field_summary, "statistical_sensitivity": model_results,
        "statistical_model_membership": membership, "statistical_influence": influence,
    }
    outputs_meta = {}
    for name, rows in outputs.items():
        path = DATA / f"{name}.csv"
        write_csv(path, rows)
        outputs_meta[path.name] = {"rows": len(rows), "sha256": sha256(path)}
        print(f"{name}: {len(rows)} rows.")
    inputs += [ROOT / "data/phase7" / name for name in ("external_publication_benchmarks.csv", "cset_ai_benchmark.csv")]
    inputs += [COVERAGE / name for name in (
        "coverage_budget.json", "coverage_queries.json.gz", "coverage_annual.csv", "venue_country_year.csv",
        "venue_query_reconciliation.csv", "host_top_buckets.csv", "index_date_sample_manifest.json",
        "index_date_sample_summary.csv",
    )]
    write_json(DATA / "validation_manifest.json", {
        "countries": len({r["iso2"] for r in panel}), "main_country_years": len(panel),
        "models": len(model_results),
        "packages": {name: version(name) for name in ("numpy", "pandas", "patsy", "scipy", "statsmodels")},
        "cash_spent_usd": 0, "input_sha256": {str(p.relative_to(ROOT)): sha256(p) for p in inputs},
        "preferred_nsf_benchmark_coverage": dict(Counter(
            row["benchmark"] for row in country_bench if row["preferred_whole_benchmark"]
        )),
        "coverage_audit_cells_matching_phase9": sum(r["live_minus_frozen"] == 0 for r in coverage),
        "outputs": outputs_meta,
    })


if __name__ == "__main__":
    main()
