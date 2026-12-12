"""Test the distinctions that protect the fractional specialization denominator."""

import sys
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from openalex import OpenAlexError, fractional_total, parse_country_buckets  # noqa: E402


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
