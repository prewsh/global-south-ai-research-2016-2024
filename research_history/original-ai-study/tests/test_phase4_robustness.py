"""Test the distinctions that protect the fractional specialization denominator."""

import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openalex import OpenAlexError  # noqa: E402
from phase4_fractional_denominators import fractional_total, parse_country_buckets  # noqa: E402
from phase4_sensitivity import leadership_bounds  # noqa: E402


def test_fractional_total_sums_recipient_country_work_credits():
    response = {
        "meta": {"count": 7},
        "group_by": [{"key": "1", "count": 2}, {"key": "2", "count": 3}, {"key": "3", "count": 2}],
    }
    assert fractional_total(parse_country_buckets(response)) == Fraction(25, 6)


@pytest.mark.parametrize("meta", [{"count": 8}, {"count": 7, "timed_out": True}])
def test_incomplete_fractional_buckets_are_rejected(meta):
    with pytest.raises(OpenAlexError):
        parse_country_buckets({"meta": meta, "group_by": [{"key": "1", "count": 7}]})


def test_missingness_bound_crosses_imputations_between_periods(monkeypatch):
    monkeypatch.setattr("phase4_sensitivity.country_codes", lambda: ["NG"])
    records = [
        {"scenario": scenario, "country": "NG", "region": "Africa",
         "early_local_first_pct": left, "recent_local_first_pct": right,
         "early_local_first_numerator": left, "recent_local_first_numerator": right}
        for scenario, left, right in (
            ("unknown_first_all_nonlocal", 50, 40), ("unknown_first_all_local", 60, 42),
        )
    ]
    result, = leadership_bounds(records)
    assert result["change_lower_pp"] == -20
    assert result["change_upper_pp"] == -8
