"""Protect the free allowance and verify that a resumed partition has no repeats."""

import importlib.util
import sqlite3
import sys
from decimal import Decimal
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from openalex import OpenAlex, OpenAlexError, year_counts  # noqa: E402

collector_spec = importlib.util.spec_from_file_location(
    "collect_publications", ROOT / "src/02_collect_publications.py"
)
collector = importlib.util.module_from_spec(collector_spec)
collector_spec.loader.exec_module(collector)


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


def test_stopped_collection_resumes_at_saved_cursor(tmp_path):
    class FakeOpenAlex:
        stopped = True

        def works(self, params):
            cursor = params["cursor"]
            calls.append(cursor)
            if cursor == "p2" and self.stopped:
                raise OpenAlexError("simulated allowance reserve")
            items = [] if cursor == "done" else [{
                "id": "https://openalex.org/W1" if cursor == "*" else "https://openalex.org/W2",
                "publication_year": 2024,
                "is_authors_truncated": False,
            }]
            next_cursor = {"*": "p2", "p2": "done", "done": None}[cursor]
            return {"response": {"results": items, "meta": {"count": 2, "next_cursor": next_cursor}}}

    calls = []
    client = FakeOpenAlex()
    path = tmp_path / "state.sqlite3"
    database = collector.open_checkpoint(path)
    with pytest.raises(OpenAlexError, match="simulated"):
        collector.collect_year(database, client, 2024, ["NG"], 2, "first pass")
    database.close()

    client.stopped = False
    with sqlite3.connect(path) as database:
        assert collector.collect_year(database, client, 2024, ["NG"], 2, "first pass") == (2, 3)
    assert calls == ["*", "p2", "p2", "done"]
