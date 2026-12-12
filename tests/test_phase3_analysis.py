"""Check that the analysis pools the right denominators and compares countries correctly."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from analyze_phase3 import COUNT_FIELDS, results  # noqa: E402
from phase3_statistics import panel_jackknife, stratified_permutation  # noqa: E402


def test_unequal_year_denominators_are_pooled_before_division():
    small, large = ({key: 0 for key in COUNT_FIELDS.values()} for _ in range(2))
    for row, national, ai, population, first_base, first_local in (
        (small, 10, 5, 100_000, 1, 1),
        (large, 100, 10, 900_000, 9, 0),
    ):
        row.update(
            total_publications_api=national, primary_ai_publications_api=ai,
            total_publications_world_api=500, primary_ai_publications_world_api=25,
            population=population, ai_primary_fractional_local=ai / 2,
            primary_collaboration_domestic_local=ai - first_base,
            primary_collaboration_south_south_local=first_base,
            primary_confirmed_cross_border_local=first_base,
            primary_local_first_inclusive_denominator_local=first_base,
            primary_local_first_inclusive_numerator_local=first_local,
        )
    result = results([small, large])
    assert result["ai_national_share_pct"] == pytest.approx(100 * 15 / 110)
    assert result["relative_specialization"] == pytest.approx((15 / 110) / (50 / 1000))
    assert result["ai_per_million"] == 15
    assert result["inclusive_leadership_pct"] == 10
    assert result["exclusive_leadership_pct"] is None


def test_reference_permutation_preserves_income_group_composition():
    rows = [
        {"income_group": income, "region": region, "result": value}
        for income, region, value in [
            ("low", "Africa", 4), ("low", "Asia", 1),
            ("high", "Africa", 3), ("high", "Latin America", 2),
        ]
    ]
    assert stratified_permutation(rows, "result") == (4, 0.0, 0.5)


def test_stratified_reference_can_be_centered_away_from_zero():
    rows = [
        {"income_group": income, "region": region, "result": value}
        for income, region, value in [
            ("small", "Africa", 2), ("small", "Asia", 0),
            ("large", "Africa", 9), ("large", "Africa", 10), ("large", "Asia", 11),
        ]
    ]
    n, center, p = stratified_permutation(rows, "result")
    assert n == 6
    assert center == pytest.approx(1.5)
    assert 0 <= p <= 1


def test_panel_recovers_the_differential_slope_with_country_and_year_effects():
    rows = [
        {
            "country": str(c), "year": y, "region": "Africa" if c <= 2 else "Asia",
            "observed_outcome": c * 9 + (y - 2020) ** 2 + 3.5 * (y - 2020) * (c <= 2),
        }
        for c in range(6) for y in range(2016, 2025)
    ]
    estimate = panel_jackknife(rows, "observed_outcome")
    assert estimate["countries"] == 6 and estimate["country_years"] == 54
    assert estimate["africa_minus_comparison_slope_per_year"] == pytest.approx(3.5)
    assert estimate["cluster_jackknife_se"] == pytest.approx(0, abs=1e-10)
