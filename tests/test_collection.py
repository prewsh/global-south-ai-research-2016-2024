"""Protect the free allowance and validate grouped count responses."""

import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openalex import OpenAlex, OpenAlexError, year_counts  # noqa: E402

def test_rate_limit_rejects_prepaid_even_with_free_remaining(monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "test-only")
    client = OpenAlex()
    monkeypatch.setattr(client, "request", lambda path: {
        "rate_limit": {
            "daily_budget_usd": 1, "daily_used_usd": 0, "daily_remaining_usd": 1,
            "prepaid_balance_usd": 0.50, "resets_at": "next day", "per_second_limits": {},
            "endpoint_costs_usd": {"list": 0.0001, "singleton": 0},
        }
    })
    with pytest.raises(OpenAlexError, match="zero prepaid"):
        client.allowance()


def test_list_stops_before_daily_reserve(monkeypatch):
    monkeypatch.setenv("OPENALEX_API_KEY", "test-only")
    client = OpenAlex()
    monkeypatch.setattr(client, "allowance", lambda: (
        {"daily_remaining_usd": "0.0100", "resets_at": "next day"}, Decimal("0.0001")
    ))
    with pytest.raises(OpenAlexError, match="allowance reserve"):
        client.require_free_capacity(singleton=False)


def test_grouped_count_fails_on_inconsistent_total():
    class BrokenGroup:
        def works(self, params):
            return {"response": {"meta": {"count": 12}, "group_by": [{"key": "2024", "count": 2}]}}

    with pytest.raises(OpenAlexError, match="did not match"):
        year_counts(BrokenGroup(), "publication_year:2024", [2024])


def test_grouped_count_rejects_timeout_even_when_partial_buckets_sum():
    class TimedOutGroup:
        def works(self, params):
            return {
                "response": {
                    "meta": {"count": 2, "timed_out": True},
                    "group_by": [{"key": "2012", "count": 2}],
                },
            }

    with pytest.raises(OpenAlexError, match="did not match"):
        year_counts(TimedOutGroup(), "publication_year:2012", [2012])
