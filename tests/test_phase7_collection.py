"""Verify the new aggregation boundaries and publisher exclusions."""

import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from build_phase6_baseline import read_csv  # noqa: E402
from build_phase7_bibliometrics import nested_buckets  # noqa: E402
from collect_phase7_fields import parse_fields  # noqa: E402
from openalex import OpenAlexError  # noqa: E402


def test_primary_fields_retain_the_unknown_group_and_must_sum_to_the_total():
    response = {
        "meta": {"count": 5},
        "group_by": [
            {"key": "https://openalex.org/fields/17", "count": 4},
            {"key": "https://openalex.org/fields/unknown", "count": 1},
        ],
    }
    assert parse_fields(response) == {"17": 4, "unknown": 1}
    response["group_by"].pop()
    with pytest.raises(OpenAlexError, match="partition"):
        parse_fields(response)


def test_nested_country_buckets_support_zero_years_and_reject_truncation():
    response = {
        "meta": {"count": 2},
        "group_by": [{"key": "2012", "count": 2, "groups": [{"key": "2", "count": 2}]}],
    }
    assert nested_buckets(response, range(2012, 2014)) == {2012: {2: 2}, 2013: {}}
    response["group_by"][0]["groups"][0]["count"] = 1
    with pytest.raises(OpenAlexError, match="incomplete"):
        nested_buckets(response, range(2012, 2014))


def test_confirmed_abstracts_adjust_only_the_matching_metrics_and_field():
    data = ROOT / "data/phase7"
    annual = {(r["scope"], r["year"]): r for r in read_csv(data / "openalex_annual_counts.csv")}
    ledger = read_csv(data / "publisher_exclusion_ledger.csv")
    fields = read_csv(data / "openalex_field_counts.csv")

    assert Counter((r["scope"], r["year"]) for r in ledger) == {("ZA", "2017"): 2, ("world", "2017"): 2}
    assert len({row["work_id"] for row in ledger}) == 2
    assert sum(float(r["fractional_science_credit_removed"]) for r in ledger if r["scope"] == "ZA") == .75
    for key in (("ZA", "2017"), ("world", "2017")):
        row = annual[key]
        assert row["science_publisher_exclusions"] == row["articles_publisher_exclusions"] == "2"
        assert row["ai_publisher_exclusions"] == row["strict_ai_publisher_exclusions"] == "0"
        adjusted = [f for f in fields if (f["scope"], f["year"]) == key
                    and f["api_count"] != f["scientific_publications"]]
        assert len(adjusted) == 1
        assert adjusted[0]["field_id"] == "17"
        assert int(adjusted[0]["api_count"]) - int(adjusted[0]["scientific_publications"]) == 2
