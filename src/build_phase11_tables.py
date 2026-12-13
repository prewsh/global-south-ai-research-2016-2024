"""Export selected frozen results as citable paper tables and CSV files."""

from dataclasses import dataclass

from build_phase6_baseline import read_csv, write_csv
from openalex import ROOT

OUT = ROOT / "outputs/tables/phase11"
REGIONS = ("Africa", "Asia", "Latin America")

MODEL_LABELS = {
    "gdp_levels_lag0_full": "GDP/person, levels",
    "gdp_levels_lag1_full": "GDP/person, levels, lag 1",
    "gdp_levels_lag2_full": "GDP/person, levels, lag 2",
    "gdp_changes_lag0_full": "GDP/person, changes",
    "gdp_changes_lag1_full": "GDP/person, changes, lag 1",
    "gdp_changes_lag2_full": "GDP/person, changes, lag 2",
    "gni_levels": "Real GNI/person, levels",
    "gdp_matched_gni_levels": "GDP/person, matched GNI levels",
    "gni_changes": "Real GNI/person, changes",
    "gdp_matched_gni_changes": "GDP/person, matched GNI changes",
    "fractional_intensity_changes_lag0": "Fractional counts, GDP changes",
    "article_intensity_changes_lag0": "Articles only, GDP changes",
    "stable_venue_changes": "Stable venues, GDP changes",
    "gdp_matched_stable_changes": "Whole counts, matched stable venues",
    "gdp_levels_country_trends": "GDP/person, country trends",
}


@dataclass(frozen=True)
class Table:
    filename: str
    title: str
    source: str
    note: str
    rows: list
    columns: tuple


def source(path):
    return read_csv(ROOT / "data" / path)


def selected_models():
    rows = {r["model"]: r for r in source("phase10/statistical_sensitivity.csv")}
    return [dict(rows[key], specification=label) for key, label in MODEL_LABELS.items()]


def country_sort(rows):
    return sorted(rows, key=lambda r: (REGIONS.index(r["region"]), r["country"]))


def benchmark_rows():
    regions = {r["iso3"]: r["region"] for r in source("phase9/country_endpoints.csv")}
    return country_sort([
        dict(r, region=regions[r["iso3"]]) for r in source("phase10/external_country_validation.csv")
        if r["preferred_whole_benchmark"] == "True"
    ])


def tables():
    baseline = country_sort(source("phase6/baseline_profiles.csv"))
    endpoints = country_sort(source("phase9/country_endpoints.csv"))
    for row in baseline:
        row["mean_population_millions"] = float(row["mean_population"]) / 1e6
    for row in [*baseline, *endpoints]:
        row["income_group"] = row["fy2016_income_group"].replace("_income", "").replace("_", "-").capitalize()
    yield Table("01_sample_baseline.csv", "Table 1. Sample and 2012–2014 baseline", "phase6/baseline_profiles.csv",
                "Population, GDP/person and publications are annual means. Intensity uses pooled population and publications. GDP/person is in constant 2021 international dollars. Income group uses FY2016.",
                baseline, (
                    ("country", "Country", ""), ("region", "Region", ""), ("income_group", "Income", ""),
                    ("mean_population_millions", "Population (millions)", ",.2f"),
                    ("mean_real_gdp_per_capita_ppp", "Real GDP/person", ",.0f"),
                    ("mean_scientific_publications", "Papers", ",.0f"),
                    ("pooled_publications_per_million", "Papers/million", ",.1f"),
                ))
    yield Table("02_publication_growth.csv", "Table 2. Publication growth by country", "phase9/country_endpoints.csv",
                "Whole counted OpenAlex articles and conference papers. CAGRs cover nine annual intervals from 2015 to 2024. World-share changes refer to the OpenAlex universe.",
                endpoints, (
                    ("country", "Country", ""), ("region", "Region", ""), ("science_publications_2015", "2015 papers", ",.0f"),
                    ("science_publications_2024", "2024 papers", ",.0f"),
                    ("science_publications_cagr_pct", "Paper CAGR (%)", ".2f"),
                    ("research_intensity_cagr_pct", "Intensity CAGR (%)", ".2f"),
                    ("real_gdp_per_capita_ppp_cagr_pct", "GDP/person CAGR (%)", ".2f"),
                    ("science_global_share_pct_change", "World share change (pp)", "+.3f"),
                ))
    divergences = source("phase10/divergence_sensitivity.csv")
    divergences = [r for r in divergences if r["threshold_pp"] == "0.5" and (
        r["publication_outcome"] == "whole_intensity" or r["economic_indicator"] == "real_gdp_per_capita_ppp")]
    for row in divergences:
        row["period_or_exclusion"] = row["sample"].replace("primary", "2015–2024").replace("_", " ")
        row["publication_measure"] = row["publication_outcome"].replace("_", " ")
        row["income_measure"] = {
            "real_gdp_per_capita_ppp": "Real GDP/person (PPP)",
            "published_real_gdp_per_capita_growth": "Published GDP/person growth",
            "real_gni_per_capita": "Real GNI/person",
            "aggregate_real_gdp": "Aggregate real GDP",
        }[row["economic_indicator"]]
    yield Table("03_economic_divergence.csv", "Table 3. Divergence across publication and economic measures",
                "phase10/divergence_sensitivity.csv",
                "Opposite directions require one annual measure above +0.5% and the other below −0.5%. At least one series is near zero when it falls within those bounds. Comparisons use available pairs. Intensity means publications per million residents.",
                divergences, (
                    ("period_or_exclusion", "Sample", ""), ("publication_measure", "Publication measure", ""),
                    ("income_measure", "Economic measure", ""), ("available_country_years", "Country-years", ",.0f"),
                    ("economy_contracts_research_grows", "Economy down, research up", ",.0f"),
                    ("economy_grows_research_contracts", "Economy up, research down", ",.0f"),
                    ("divergent_country_years", "Total divergent", ",.0f"),
                    ("divergent_pct", "Divergent (%)", ".1f"),
                ))
    yield Table("04_panel_models.csv", "Table 4. Economic associations and sensitivity models",
                "phase10/statistical_sensitivity.csv",
                "OLS level models use country and year effects. First differences are adjacent changes in log values with year effects. The country-trend row adds country-specific linear trends. All intervals use country-cluster CR2 with Satterthwaite degrees of freedom. The full model table retains all 70 estimates.",
                selected_models(), (
                    ("specification", "Specification", ""), ("observations", "Country-years", ",.0f"),
                    ("countries", "Countries", ",.0f"), ("estimate", "Slope", ".3f"), ("cr2_se", "CR2 SE", ".3f"),
                    ("satterthwaite_df", "df", ".2f"), ("ci_low", "95% lower", ".3f"), ("ci_high", "95% upper", ".3f"),
                ))
    transition = source("phase10/income_transition_sensitivity.csv")
    for row in transition:
        row["window"] = "Exclude analysis-year 2015" if row["boundary_2015_excluded"] == "True" else "Full study period"
    yield Table("05_income_transitions.csv", "Table 5. Income transitions by timing rule",
                "phase10/income_transition_sensitivity.csv",
                "Growth medians compare the same 2015 and 2024 endpoints. January assigns a July classification to the following calendar year. Excluding analysis-year 2015 therefore retains the two July 2015 events in the January comparison.",
                transition, (
                    ("alignment", "Alignment", ""), ("window", "Window", ""),
                    ("transition_countries", "Transition countries", ".0f"), ("events", "Events", ".0f"),
                    ("upward_events", "Up", ".0f"), ("downward_events", "Down", ".0f"),
                    ("reversal_countries", "Reversal countries", ".0f"),
                    ("transition_median_intensity_cagr", "Transition CAGR (%)", ".2f"),
                    ("stable_median_intensity_cagr", "Other CAGR (%)", ".2f"),
                ))
    samples = {"preferred_whole": "Preferred matched whole", "common_2015_2023_whole": "2015–2023 whole",
               "common_2015_2023_fractional": "2015–2023 fractional"}
    regional = [r for r in source("phase10/external_benchmark_summary.csv")
                if r["region"] in REGIONS and r["benchmark_sample"] in samples]
    for row in regional:
        row["comparison"] = samples[row["benchmark_sample"]]
    yield Table("06_regional_benchmark.csv", "Table 6. Regional median research intensity growth",
                "phase10/external_benchmark_summary.csv",
                "Each regional median uses six selected countries. The preferred benchmark ends in 2023 or 2024 by country. Each OpenAlex comparison uses its matching endpoint.",
                regional, (
                    ("comparison", "Comparison", ""), ("region", "Region", ""), ("countries", "Countries", ".0f"),
                    ("openalex_intensity_cagr_median_pct", "OpenAlex CAGR (%)", ".2f"),
                    ("external_intensity_cagr_median_pct", "Scopus CAGR (%)", ".2f"),
                ))
    ai = [r for r in source("phase10/ai_definition_summary.csv") if not r["excluded_country"]]
    for row in ai:
        row["count_basis"] = {"whole_primary": "Primary AI, whole counts", "whole_strict": "Strict AI, whole counts",
                              "article_primary": "Primary AI, articles only",
                              "fractional_primary": "Primary AI, fractional counts"}[row["definition"]]
    yield Table("07_ai_specialization.csv", "Table 7. AI share and specialization sensitivity",
                "phase10/ai_definition_summary.csv",
                "An increase compares 2024 with 2015. Relative specialization divides the national AI share by the worldwide AI share under the same AI definition and counting basis.",
                ai, (
                    ("count_basis", "Definition", ""), ("countries", "Countries", ".0f"),
                    ("national_ai_share_increased", "Higher national share", ".0f"),
                    ("relative_ai_specialization_increased", "Higher relative specialization", ".0f"),
                    ("above_world_benchmark_in_2024", "Above world in 2024", ".0f"),
                ))
    yield Table("S1_external_country_comparison.csv", "Table S1. External validation by country",
                "phase10/external_country_validation.csv",
                "Matched whole counts start in 2015. The preferred 2024 Scopus release covers 11 countries. Earlier Scopus figures supply the other seven through 2023. Gaps are OpenAlex minus Scopus.",
                benchmark_rows(), (
                    ("country", "Country", ""), ("year_end", "End year", ""), ("openalex_start", "OpenAlex 2015", ",.0f"),
                    ("openalex_end", "OpenAlex end", ",.0f"), ("external_start", "Scopus 2015", ",.0f"),
                    ("external_end", "Scopus end", ",.0f"), ("openalex_growth_pct", "OpenAlex rise (%)", ".1f"),
                    ("external_growth_pct", "Scopus rise (%)", ".1f"), ("growth_difference_pp", "Gap (pp)", "+.1f"),
                ))


def display(value, fmt):
    if value == "":
        return "—"
    return format(float(value), fmt) if fmt else str(value).replace("|", "&#124;")


def export():
    OUT.mkdir(parents=True, exist_ok=True)
    lines = ["# Tables for the paper", "", "CSV files retain the precision of the source results. Display values are rounded."]
    for table in tables():
        fields = [field for field, _, _ in table.columns]
        write_csv(OUT / table.filename, [{field: r[field] for field in fields} for r in table.rows], fields)
        lines.extend(("", f"## {table.title}", "", table.note, "",
                      f"[CSV]({table.filename}) · [Source table](../../../data/{table.source})", "",
                      "| " + " | ".join(label for _, label, _ in table.columns) + " |",
                      "| " + " | ".join("---:" if fmt else "---" for _, _, fmt in table.columns) + " |"))
        lines.extend("| " + " | ".join(display(row[key], fmt) for key, _, fmt in table.columns) + " |"
                     for row in table.rows)
    (OUT / "paper_tables.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    export()
