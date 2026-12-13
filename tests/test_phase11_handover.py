"""Verify handover tables retain result precision and the independent checks run."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from build_phase11_tables import tables  # noqa: E402
from verify_phase11_release import manifest_files, review  # noqa: E402


def test_handover_keeps_matched_years_and_source_precision():
    results = {table.filename: table for table in tables()}
    model = results["04_panel_models.csv"].rows[0]
    assert len(model["estimate"].split(".")[1]) > 3
    benchmark = results["S1_external_country_comparison.csv"].rows
    assert sum(row["year_end"] == "2023" for row in benchmark) == 7
    assert sum(row["year_end"] == "2024" for row in benchmark) == 11


def test_frozen_files_and_independent_review():
    assert manifest_files() >= 129
    assert len(review()) == 5
