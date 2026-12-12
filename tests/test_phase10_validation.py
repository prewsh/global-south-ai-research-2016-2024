"""Check matched periods, independent estimates and venue-audit boundaries."""

import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from build_phase6_baseline import read_csv  # noqa: E402
from collect_phase10_coverage import nested_years  # noqa: E402
from collect_phase10_index_dates import summarize  # noqa: E402
from phase10_benchmarks import compare_external, divergence_sensitivity  # noqa: E402
from phase10_models import independent_formula, model_specs, passes_scenario  # noqa: E402
from run_phase10_validation import load_panel  # noqa: E402


def test_exhaustive_venue_counts_are_reconciled():
    response = {"count": 4, "groups": [["2024", "2024", 4, [["https://openalex.org/S123", "Journal", 3]]]]}
    counts, venues = nested_years(response)
    assert counts[2024] == 4
    assert venues[2024] == {"S123": ("Journal", 3)}
    with pytest.raises(ValueError, match="counts failed to reconcile"):
        nested_years(response, exhaustive=True)
    response["groups"][0][-1].append(["S456", "Other journal", 1])
    assert nested_years(response, exhaustive=True)[1][2024]["S456"] == ("Other journal", 1)


def test_index_date_placeholder_and_equal_follow_up():
    archive = {
        "samples": [{
            "iso2": "NG", "publication_year": 2015,
            "created_date_counts": {"2016-06-24": 80, "2014-09-05": 2, "2016-12-31": 7,
                                    "2017-01-01": 10, "missing": 1},
        }],
    }
    result = summarize(archive)[0]
    assert result["legacy_mag_date"] == 80
    assert result["nonlegacy_dates_on_or_after_publication_year"] == 17
    assert result["by_end_of_following_year"] == 7
    assert result["late_pct_of_evaluable_sample"] == pytest.approx(1000 / 17)


def test_external_growth_uses_each_countrys_matched_years():
    country, _ = compare_external(load_panel("panel_2015_2024.csv"), load_panel("baseline_2012_2014.csv"))
    chosen = {row["iso3"]: row for row in country if row["preferred_whole_benchmark"]}
    assert Counter(row["year_end"] for row in chosen.values()) == {2024: 11, 2023: 7}
    assert sum(row["comparable_annual_growth_rates"] for row in chosen.values()) == 173
    assert all(row["year_start"] == 2015 and row["endpoint_direction_agrees"] for row in chosen.values())
    assert chosen["NGA"]["external_intensity_cagr_pct"] == pytest.approx(12.697, abs=.01)
    assert chosen["NGA"]["gdp_pc_cagr_pct"] < 0
    assert all(chosen[code]["external_global_share_change_pp"] < 0 for code in ("BRA", "MEX"))


def test_divergence_uses_compatible_counts_and_complete_cases():
    rows = divergence_sensitivity(load_panel("panel_2015_2024.csv"), load_panel("baseline_2012_2014.csv"),
                                  load_panel("extension_2025.csv"))
    gdp = "real_gdp_per_capita_ppp"
    lookup = {(r["sample"], r["publication_outcome"], r["economic_indicator"], r["threshold_pp"]): r for r in rows}
    for outcome, count in (("whole_intensity", 45), ("fractional_intensity", 46),
                           ("article_intensity", 48), ("fractional_global_share", 49)):
        result = lookup["primary", outcome, gdp, .5]
        assert result["available_country_years"] == 180
        assert result["divergent_country_years"] == count
    gni = lookup["primary", "whole_intensity", "real_gni_per_capita", .5]
    assert gni["missing_country_years"] == 31
    assert gni["matched_primary_divergent_count"] == 38
    extension = lookup["matched_2025_countries_2015_2025", "whole_intensity", gdp, .5]
    assert extension["available_country_years"] == 121


def test_pandemic_windows_include_both_differenced_endpoints():
    specs = {spec.name: spec for spec in model_specs()}
    changes = specs["gdp_changes_lag2_omit_pandemic_windows"]
    levels = specs["gdp_levels_lag2_omit_pandemic_windows"]
    assert not passes_scenario(changes, {"iso2": "NG", "year": 2024})
    assert passes_scenario(levels, {"iso2": "NG", "year": 2024})


def test_independent_formula_reproduces_main_level_slope():
    panel = load_panel("panel_2015_2024.csv")
    spec = next(spec for spec in model_specs() if spec.name == "gdp_levels_lag0_full")
    stored = next(r for r in read_csv(ROOT / "data/phase9/model_estimates.csv")
                  if r["model"] == "gdp_levels_lag0" and r["contrast"] == "pooled")
    estimate = independent_formula(spec, panel, float(stored["estimate"]))
    assert estimate == pytest.approx(1.6354, abs=.0001)
