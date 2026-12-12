"""Check calendar-year lags, matched denominators and optional-data gaps."""

import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from build_phase6_baseline import read_csv  # noqa: E402
from build_phase8_panel import DATA, growth, index_rows, ratio  # noqa: E402


@pytest.fixture(scope="module")
def panels():
    names = ("panel_2015_2024", "baseline_2012_2014", "extension_2025")
    return {
        name: index_rows(read_csv(DATA / f"{name}.csv"), ("iso2", "year"), name)
        for name in names
    }


def test_2015_growth_and_lags_use_the_adjacent_baseline_years(panels):
    primary, baseline = panels["panel_2015_2024"], panels["baseline_2012_2014"]
    assert len(primary) == 180 and len(baseline) == 54
    for code, year in primary:
        if year == 2015:
            row, prior, earlier = primary[code, year], baseline[code, year - 1], baseline[code, year - 2]
            assert row["real_gdp_per_capita_ppp_lag1"] == prior["real_gdp_per_capita_ppp"]
            assert row["real_gdp_per_capita_ppp_lag2"] == earlier["real_gdp_per_capita_ppp"]
            expected = growth(float(row["research_intensity"]), float(prior["research_intensity"]))
            assert float(row["research_intensity_growth_pct"]) == pytest.approx(expected)
            assert row["delta_log_real_gdp_per_capita_ppp_lag2"] == earlier["delta_log_real_gdp_per_capita_ppp"]


def test_fractional_specialization_uses_fractional_national_and_world_denominators(panels):
    row = panels["panel_2015_2024"]["ZA", 2017]
    country = ratio(float(row["fractional_ai_publications"]), float(row["fractional_science_publications"]), 100)
    world = ratio(float(row["world_fractional_ai_publications"]),
                  float(row["world_fractional_science_publications"]), 100)
    assert float(row["fractional_ai_national_share_pct"]) == pytest.approx(country)
    assert float(row["fractional_ai_relative_specialization"]) == pytest.approx(country / world)


def test_missing_values_remain_blank_and_zero_papers_are_a_valid_numerator(panels):
    extension = panels["extension_2025"]
    assert len(extension) == 18
    assert sum(bool(row["science_publications"]) for row in extension.values()) == 11
    assert extension["DZ", 2025]["research_intensity"] == ""
    assert extension["DZ", 2025]["missing_science_publications"] == "True"
    assert extension["DZ", 2025]["january_transition_direction"] == "up"
    assert extension["DZ", 2025]["july_transition_direction"] == ""
    assert ratio(0, 15) == 0
    assert growth(8, 0) is None
    assert growth(8, None) is None


def test_alternative_alignment_keeps_official_dates_and_shifts_event_years():
    events = read_csv(DATA / "income_transitions.csv")
    assert Counter(row["alignment"] for row in events) == {"july": 8, "january": 7}
    january = next(row for row in events if row["iso2"] == "KE" and row["alignment"] == "january")
    assert (january["year"], january["fiscal_year"], january["effective_date"]) == ("2016", "2016", "2015-07-01")
    assert not any(row["alignment"] == "january" and row["iso2"] == "DZ" and row["direction"] == "up"
                   for row in events)
