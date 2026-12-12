"""Protect the July income-year alignment and the expanded baseline joins."""

import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from build_phase6_baseline import (  # noqa: E402
    COUNTRIES, INPUTS, baseline_tables, income_tables, peer_tables, read_csv,
)


def test_july_2015_is_fy2016_and_preserves_baseline_boundary_events():
    countries = read_csv(COUNTRIES)
    inputs = json.loads(INPUTS.read_text())
    history, events = income_tables(countries, inputs["world_bank"]["income_by_fiscal_year"])

    assert len({(row["iso3"], row["calendar_year"]) for row in history}) == 180
    kenya = next(row for row in history if row["iso2"] == "KE" and row["calendar_year"] == 2015)
    assert (kenya["january_fiscal_year"], kenya["july_fiscal_year"], kenya["gni_reference_calendar_year"]) == (
        2015, 2016, 2014,
    )
    assert (kenya["january_income_group"], kenya["july_income_group"]) == (
        "low_income", "lower_middle_income",
    )
    assert {row["iso2"] for row in events if row["baseline_boundary_event"]} == {"KE", "BD"}
    assert Counter(row["iso2"] for row in events if not row["baseline_boundary_event"]) == {
        "GT": 1, "ID": 3, "DZ": 2,
    }


def test_baseline_joins_are_complete_and_preserve_reused_rows():
    countries = read_csv(COUNTRIES)
    inputs = json.loads(INPUTS.read_text())
    baseline, profiles = baseline_tables(countries, inputs)

    assert len({(row["iso3"], row["year"]) for row in baseline}) == 54
    assert Counter(row["publication_count_source"] for row in baseline) == {
        "archived_2013_2015_openalex_counts": 16,
        "phase6_grouped_openalex_counts": 38,
    }
    assert len(profiles) == 18
    pairs = peer_tables(profiles)
    assert len(pairs) == 54
    assert sum(row["close_on_baseline_screen"] for row in pairs) == 21
