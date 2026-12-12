"""Check a model with a known CR2 result and the research comparison boundaries."""

import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from build_phase6_baseline import read_csv  # noqa: E402
from phase9_descriptives import compound_growth, growth_category  # noqa: E402
from phase9_models import fit_cr2  # noqa: E402


def test_cr2_matches_equal_size_cluster_mean_standard_error():
    means = [1, 2, 5, 4]
    outcomes = np.repeat(means, 2)
    clusters = np.repeat(["A", "B", "C", "D"], 2)
    estimate, diagnostics = fit_cr2(np.ones((8, 1)), outcomes, clusters, np.ones((1, 1)))
    result = estimate[0]
    assert result["estimate"] == pytest.approx(np.mean(means))
    assert result["cr2_se"] == pytest.approx(np.std(means, ddof=1) / 2)
    assert result["satterthwaite_df"] == pytest.approx(3)
    assert diagnostics["countries"] == result["clusters_with_cr2_weight"] == 4


def test_growth_threshold_and_calendar_interval_boundary():
    assert growth_category(.5, 2, .5) == "neutral_on_at_least_one_axis"
    assert growth_category(1, -.5001, .5) == "economy_grows_research_contracts"
    assert growth_category(-1, 2, .5) == "economy_contracts_research_grows"
    assert growth_category(None, 0, 0) == "missing"
    assert compound_growth(100, 100 * 1.1 ** 9, 9) == pytest.approx(10)


def test_gni_and_gdp_follow_the_same_matched_model_samples():
    base = ROOT / "data/phase9"
    samples = read_csv(base / "model_samples.csv")
    for kind, expected in (("levels", 153), ("changes", 149)):
        gni = {(r["iso2"], r["year"]) for r in samples if r["model"] == f"real_gni_{kind}" and r["included"] == "True"}
        gdp = {(r["iso2"], r["year"]) for r in samples if r["model"] == f"matched_gdp_{kind}" and r["included"] == "True"}
        assert len(gni) == expected and gni == gdp
    windows = read_csv(base / "income_event_windows.csv")
    assert Counter(row["available"] for row in windows) == {"True": 37, "False": 3}
    assert not any(int(row["calendar_year"]) > 2024 and row["available"] == "True" for row in windows)
