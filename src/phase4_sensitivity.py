"""Sensitivity comparisons against the frozen Phase 3 analysis."""

from dataclasses import dataclass
from statistics import mean

import duckdb
from scipy.stats import spearmanr

from analyze_phase3 import CATEGORIES, difference, percent_growth, ratio, read_csv
from openalex import ROOT, country_codes
from phase3_statistics import fixed_effect_slope
from prepare_publications import OUTPUT as PARQUET

TABLES = ROOT / "outputs/tables"
OUT = TABLES / "phase4"
PANEL_ROOT = ROOT / "data/processed"
EARLY = (2016, 2018)
RECENT = (2022, 2024)


@dataclass(frozen=True)
class Scenario:
    name: str
    ai: str = "primary"
    articles: bool = False
    weight: str = "1.0"
    restrict: str = "TRUE"
    collaboration: str = "collaboration"
    local_first: str = "first_author_local_inclusive"
    early: tuple = EARLY
    recent: tuple = RECENT
    output_comparable: bool = True


SCENARIOS = (
    Scenario("phase3_primary"),
    Scenario("strict_ai", ai="strict"),
    Scenario("expanded_ai", ai="expanded"),
    Scenario("articles_only", articles=True),
    Scenario("fractional", weight="fractional_credit"),
    Scenario("complete_affiliation_cases", restrict="NOT affiliation_incomplete", output_comparable=False),
    Scenario("exclusive_local_first", local_first="first_author_local_exclusive"),
    Scenario("unknown_first_all_nonlocal", local_first="coalesce(first_author_local_inclusive, FALSE)"),
    Scenario("unknown_first_all_local", local_first="coalesce(first_author_local_inclusive, TRUE)"),
    Scenario("cross_border_requires_two_authors", collaboration=(
        "CASE WHEN observed_international_affiliations AND NOT confirmed_cross_border_coauthorship "
        "THEN 'unknown' ELSE collaboration END"
    )),
    Scenario("recognize_observed_south_with_partial_data", collaboration=(
        "CASE WHEN collaboration = 'unknown' AND length(foreign_partners) > length(unknown_foreign_partners) "
        "THEN 'south_south' ELSE collaboration END"
    )),
    Scenario("exclude_2024", recent=(2022, 2023)),
    Scenario("include_2025_latest_three_years", recent=(2023, 2025)),
    Scenario("include_2025_four_year_recent_window", recent=(2022, 2025)),
    Scenario("single_year_endpoints", early=(2016, 2016), recent=(2024, 2024)),
)
CHANGE_FIELDS = ("national_ai_share_pct", "relative_ai_specialization", "domestic_pct",
                 "south_south_pct", "north_south_pct", "unknown_pct", "local_first_pct")


def write_rows(path, rows):
    import csv

    if not rows:
        raise ValueError(f"An output table is empty: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    with temp.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def truth_weight(condition):
    return f"sum(CASE WHEN {condition} THEN w ELSE 0 END ORDER BY work_id)"


def measure(db, scenario):
    label_conditions = {category: f"label = '{category}'" for category in CATEGORIES}
    category_columns = ",\n".join(
        f"{truth_weight(condition)} AS {name}" for name, condition in label_conditions.items()
    )
    article = "AND publication_type = 'article'" if scenario.articles else ""
    rows = db.execute(f"""
        WITH selected AS (
            SELECT work_id, country, year, ({scenario.weight})::DOUBLE AS w,
                {scenario.collaboration} AS label, confirmed_cross_border_coauthorship AS confirmed,
                {scenario.local_first} AS local_first
            FROM links
            WHERE ai_{scenario.ai} AND ({scenario.restrict}) {article}
        )
        SELECT country, year,
            sum(w ORDER BY work_id) AS ai_output,
            {category_columns},
            {truth_weight('confirmed AND local_first')} AS local_first_numerator,
            {truth_weight('confirmed AND local_first IS NOT NULL')} AS local_first_denominator,
            {truth_weight('confirmed')} AS confirmed_cross_border
        FROM selected GROUP BY country, year ORDER BY country, year
    """)
    names = [c[0] for c in rows.description]
    return {(row[0], row[1]): dict(zip(names, row)) for row in rows.fetchall()}


def pool(annual, panels, scenario, country, interval):
    years = list(range(interval[0], interval[1] + 1))
    metrics = ["ai_output", *CATEGORIES, "local_first_numerator", "local_first_denominator", "confirmed_cross_border"]
    totals = {k: sum(annual.get((country, y), {}).get(k, 0) for y in years) for k in metrics}
    if not totals["local_first_numerator"] <= totals["local_first_denominator"] <= totals["confirmed_cross_border"] + 1e-7:
        raise ValueError("A local first-author denominator is inconsistent.")
    if abs(sum(totals[c] for c in CATEGORIES) - totals["ai_output"]) > 1e-7:
        raise ValueError("Collaboration categories do not sum to the scenario's output.")

    national_share, relative, world_share = None, None, None
    population = [panels[country, y]["population"] for y in years]
    intensity = (
        ratio(totals["ai_output"], sum(int(n) for n in population), 1_000_000)
        if scenario.output_comparable and all(population) else None
    )
    if scenario.weight == "1.0" and scenario.output_comparable:
        total_field = "total_articles" if scenario.articles else "total_publications"
        ai_field = "primary_ai_articles" if scenario.articles else f"{scenario.ai}_ai_publications"
        national_total = sum(int(panels[country, year][f"{total_field}_api"]) for year in years)
        world_total = sum(int(panels[country, year][f"{total_field}_world_api"]) for year in years)
        world_ai = sum(int(panels[country, year][f"{ai_field}_world_api"]) for year in years)
        national_share = ratio(totals["ai_output"], national_total, 100)
        relative = ratio(national_share, ratio(world_ai, world_total, 100))
        world_share = ratio(totals["ai_output"], world_ai, 100)
    return {
        **totals,
        "annualized_output": totals["ai_output"] / len(years) if scenario.output_comparable else None,
        "ai_per_million": intensity, "national_ai_share_pct": national_share,
        "relative_ai_specialization": relative, "world_ai_share_pct": world_share,
        **{f"{c}_pct": ratio(totals[c], totals["ai_output"], 100) for c in CATEGORIES},
        "local_first_pct": ratio(totals["local_first_numerator"], totals["local_first_denominator"], 100),
    }


def compare(db, panels, scenario):
    annual = measure(db, scenario)
    results = []
    for country in sorted(country_codes()):
        early, recent = [pool(annual, panels, scenario, country, bounds) for bounds in (scenario.early, scenario.recent)]
        endpoints = [annual.get((country, year), {}).get("ai_output", 0.0) for year in (scenario.early[0], scenario.recent[-1])]
        elapsed = scenario.recent[-1] - scenario.early[0]
        r = ratio(endpoints[1], endpoints[0])
        cagr = 100 * (r ** (1 / elapsed) - 1) if elapsed and r is not None and scenario.output_comparable else None
        growth = (
            percent_growth(recent["annualized_output"], early["annualized_output"])
            if scenario.output_comparable else None
        )
        inp = panels[country, 2016]
        results.append({
            "scenario": scenario.name, "country": country, "region": inp["region"],
            "early_period": "-".join(map(str, scenario.early)), "recent_period": "-".join(map(str, scenario.recent)),
            "endpoint_ai_cagr_pct": cagr, "annualized_output_growth_pct": growth,
            **{f"early_{k}": v for k, v in early.items()},
            **{f"recent_{k}": v for k, v in recent.items()},
            **{f"change_{k}": difference(recent[k], early[k]) for k in CHANGE_FIELDS},
        })
    return results


def summarize(results):
    by_scenario = {}
    for row in results:
        by_scenario.setdefault(row["scenario"], []).append(row)
    fields = ["endpoint_ai_cagr_pct", "annualized_output_growth_pct", *[f"change_{key}" for key in CHANGE_FIELDS]]
    totals = []
    for name, rows in by_scenario.items():
        for field in fields:
            africa = [r[field] for r in rows if r["region"] == "Africa" and r[field] is not None]
            other = [r[field] for r in rows if r["region"] != "Africa" and r[field] is not None]
            a, b = mean(africa) if africa else None, mean(other) if other else None
            totals.append({
                "scenario": name, "measure": field, "african_countries": len(africa), "comparison_countries": len(other),
                "african_positive": sum(v > 0 for v in africa), "african_negative": sum(v < 0 for v in africa),
                "african_mean": a, "comparison_mean": b, "africa_minus_comparison": difference(a, b),
            })
    return totals


def leadership_bounds(results):
    extremes = {(r["scenario"], r["country"]): r for r in results}
    rows = []
    for country in sorted(country_codes()):
        lo = extremes["unknown_first_all_nonlocal", country]
        hi = extremes["unknown_first_all_local", country]
        rows.append({
            "country": country, "region": lo["region"],
            "early_lower_pct": lo["early_local_first_pct"], "early_upper_pct": hi["early_local_first_pct"],
            "recent_lower_pct": lo["recent_local_first_pct"], "recent_upper_pct": hi["recent_local_first_pct"],
            "change_lower_pp": difference(lo["recent_local_first_pct"], hi["early_local_first_pct"]),
            "change_upper_pp": difference(hi["recent_local_first_pct"], lo["early_local_first_pct"]),
            "early_unknown_confirmed_links": hi["early_local_first_numerator"] - lo["early_local_first_numerator"],
            "recent_unknown_confirmed_links": hi["recent_local_first_numerator"] - lo["recent_local_first_numerator"],
        })
    return rows


def leave_one_out():
    changes = read_csv(TABLES / "phase3/country_changes.csv")
    annual = read_csv(TABLES / "phase3/annual_metrics.csv")
    model_fields = ("ai_national_share_pct", "inclusive_leadership_pct")
    for row in annual:
        row["year"] = int(row["year"])
        for key in model_fields:
            row[key] = float(row[key])
    rows = []
    for exclusion in [None, *sorted(country_codes())]:
        included = [r for r in changes if r["country"] != exclusion]
        selected_annual = [r for r in annual if r["country"] != exclusion]
        outcome = {
            "excluded_country": exclusion or "none", "countries": len(included),
            "african_countries": sum(r["region"] == "Africa" for r in included),
        }
        for metric in ("ai_cagr_pct", *[f"change_{x}" for x in (
            "ai_national_share_pct", "relative_specialization", "domestic_pct", "south_south_pct",
            "north_south_pct", "inclusive_leadership_pct",
        )]):
            by_group = {
                is_african: [float(r[metric]) for r in included if (r["region"] == "Africa") == is_african]
                for is_african in (True, False)
            }
            outcome[f"africa_minus_comparison_{metric}"] = mean(by_group[True]) - mean(by_group[False])
        outcome["spearman_specialization_change_vs_leadership_change"] = float(spearmanr(
            [float(r["change_ai_national_share_pct"]) for r in included],
            [float(r["change_inclusive_leadership_pct"]) for r in included],
        ).statistic)
        for key in model_fields:
            outcome[f"africa_minus_comparison_slope_{key}"] = fixed_effect_slope(selected_annual, key)
        rows.append(outcome)
    return rows


def verify_primary(results, panels):
    phase3 = {r["country"]: r for r in read_csv(TABLES / "phase3/country_changes.csv")}
    for row in results:
        if row["scenario"] != "phase3_primary":
            continue
        reference = phase3[row["country"]]
        for actual, expected in {
            "endpoint_ai_cagr_pct": "ai_cagr_pct",
            "change_national_ai_share_pct": "change_ai_national_share_pct",
            "change_relative_ai_specialization": "change_relative_specialization",
            "change_domestic_pct": "change_domestic_pct",
            "change_south_south_pct": "change_south_south_pct",
            "change_north_south_pct": "change_north_south_pct",
            "change_unknown_pct": "change_unknown_pct",
            "change_local_first_pct": "change_inclusive_leadership_pct",
        }.items():
            if abs(row[actual] - float(reference[expected])) > 1e-10:
                raise ValueError(f"Phase 4 baseline mismatch for {row['country']}: {actual}.")
    if len(panels) != 120 or {key[1] for key in panels} != set(range(2016, 2026)):
        raise ValueError("Wrong country-year vintage or incomplete 2025 extension.")


def main():
    files = [PANEL_ROOT / f"country_year_{name}.csv" for name in ("2016_2024", "2025")]
    panels = {(r["country"], int(r["year"])): r for f in files for r in read_csv(f)}
    with duckdb.connect() as db:
        db.read_parquet([str(PARQUET / period / "publication_country.parquet")
                         for period in ("primary", "extension")]).create_view("links")
        results = [row for scenario in SCENARIOS for row in compare(db, panels, scenario)]
    verify_primary(results, panels)
    write_rows(OUT / "country_sensitivity.csv", results)
    write_rows(OUT / "regional_sensitivity.csv", summarize(results))
    write_rows(OUT / "first_author_missingness_bounds.csv", leadership_bounds(results))
    write_rows(OUT / "leave_one_country_out.csv", leave_one_out())
    print(f"Saved {len(SCENARIOS)} sensitivity scenarios for {len(country_codes())} countries and 12 leave-one-out checks.")


if __name__ == "__main__":
    main()
