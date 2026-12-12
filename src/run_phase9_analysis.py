"""Run the five Phase 9 research questions from the frozen Phase 8 panel."""

import json
from collections import defaultdict
from itertools import product

import matplotlib
import numpy as np
import scipy

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from build_phase6_baseline import BASELINE, STUDY, read_csv, sha256, write_csv
from build_phase8_panel import DATA as PHASE8, index_rows, number
from openalex import ROOT, write_json
from phase9_descriptives import (
    disciplinary_analysis, divergence, endpoints, regional_income, transition_analysis, world_trend,
)
from phase9_models import GDP_DIFFERENCE, GDP_LEVEL, Y_DIFFERENCE, Y_LEVEL, run_models

DATA = ROOT / "data/phase9"
FIGURES = ROOT / "outputs/figures/phase9"
PANEL_NUMERIC = (
    "year", "population", "science_publications", "ai_publications", "world_science_publications",
    "world_ai_publications", "science_publications_growth_pct", "research_intensity", "science_global_share_pct",
    "ai_national_share_pct", "ai_world_share_pct", "ai_relative_specialization", "research_intensity_growth_pct",
    "real_gdp_per_capita_ppp", "real_gdp_per_capita_ppp_growth_pct", "real_gdp_per_capita_growth",
    "real_gni_per_capita", "real_gni_per_capita_growth_pct", "research_economic_growth_gap_pp",
    Y_LEVEL, Y_DIFFERENCE, GDP_LEVEL, GDP_DIFFERENCE, f"{GDP_LEVEL}_lag1", f"{GDP_LEVEL}_lag2",
    f"{GDP_DIFFERENCE}_lag1", f"{GDP_DIFFERENCE}_lag2",
)
COUNT_COLUMNS = {"year", "population", "science_publications", "ai_publications",
                 "world_science_publications", "world_ai_publications"}


def inputs():
    manifest_path = PHASE8 / "quality_manifest.json"
    manifest = json.loads(manifest_path.read_text())
    filenames = ("panel_2015_2024.csv", "baseline_2012_2014.csv", "field_panel_2015_2024.csv",
                 "income_transitions.csv", "income_trajectories.csv")
    tables = []
    for filename in filenames:
        path = PHASE8 / filename
        expected = manifest["outputs"][filename]
        records = read_csv(path)
        if sha256(path) != expected["sha256"] or len(records) != expected["rows"]:
            raise ValueError(f"Phase 8 fingerprint or row count differs for {filename}.")
        tables.append(records)
    panel, baseline, fields, events, trajectories = tables
    codes = {row["iso2"] for row in panel}
    if len(codes) != 18:
        raise ValueError("Phase 9 requires the complete primary country sample.")
    for rows, years in ((panel, STUDY), (baseline, BASELINE)):
        index_rows(rows, ("iso2", "year"), "Phase 9 source panel", set(product(codes, years)))
        for row in rows:
            for key in PANEL_NUMERIC:
                row[key] = number(row[key], int if key in COUNT_COLUMNS else float)
    panel.sort(key=lambda row: (row["iso2"], row["year"]))
    baseline.sort(key=lambda row: (row["iso2"], row["year"]))
    for row in fields:
        for key in ("year", "field_publications", "world_field_publications"):
            row[key] = int(row[key])
    field_ids = {row["field_id"] for row in fields}
    if len(field_ids) != 27:
        raise ValueError("Phase 9 requires 26 classified fields and the unclassified group.")
    index_rows(fields, ("iso2", "year", "field_id"), "Phase 9 fields", set(product(codes, STUDY, field_ids)))
    return panel, baseline, fields, events, trajectories, manifest_path


def annual_output(panel):
    header = ("iso2", "country", "region", "fy2016_income_group", "year", "science_publications", "population",
              "science_publications_growth_pct", "research_intensity", "research_intensity_growth_pct",
              "science_global_share_pct", "ai_publications", "ai_national_share_pct", "ai_relative_specialization")
    return [{key: row[key] for key in header} for row in panel]


def plot_transitions(windows, path):
    grouped = defaultdict(list)
    for row in windows:
        grouped[row["event_year"], row["country"]].append(row)
    fig, axes = plt.subplots(2, 4, figsize=(11.8, 6.1), sharex=True, sharey=True)
    fig.subplots_adjust(left=.075, right=.98, bottom=.20, top=.82, hspace=.48, wspace=.19)
    fig.text(.075, .94, "Research intensity around income-group transitions", fontsize=19, weight="bold")
    fig.text(.075, .892, "Publications per million residents, indexed to 100 in the year before each transition",
             fontsize=10.5, color="#465566")
    chosen, benchmark, accent = "#006c62", "#6d7884", "#b64524"
    for ax, ((year, country), rows) in zip(axes.flat, sorted(grouped.items()), strict=True):
        offsets = [r["relative_year"] for r in rows]
        ax.axvline(0, color=accent, linewidth=1.05, alpha=.70)
        ax.axhline(100, color="#d7dee6", linewidth=.9, zorder=0)
        ax.plot(offsets, [r["stable_country_median_index"] for r in rows], linestyle="--", color=benchmark)
        ax.plot(offsets, [r["research_intensity_index_prior_year_100"] for r in rows],
                marker="o", markersize=3.8, color=chosen, linewidth=1.7)
        direction = "upgrade" if rows[0]["direction"] == "up" else "downgrade"
        overlap = " *" if rows[0]["event_window_overlaps"] else ""
        ax.set_title(f"{country} · {year}\n{direction}{overlap}", fontsize=10, loc="left", pad=6)
        ax.set_xticks(offsets, ["−2", "−1", "0", "+1", "+2"])
        ax.set_xlim(-2.12, 2.12)
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#a8b3bc")
        ax.tick_params(length=2, labelsize=8, colors="#465566")
    fig.supxlabel("Calendar years from the transition", y=.133, fontsize=10)
    fig.legend(handles=[
        Line2D([], [], marker="o", color=chosen, label="Country"),
        Line2D([], [], linestyle="--", color=benchmark, label="Median of 13 countries without a transition"),
    ], loc="lower left", bbox_to_anchor=(.065, .062), frameon=False, ncol=2, fontsize=9)
    fig.text(.075, .034, "* Overlaps another event window. The 2015 events use the 2012–2014 baseline. "
             "Observations end in 2024.", fontsize=8.5, color="#465566")
    fig.savefig(path, dpi=210, facecolor="white")
    plt.close(fig)


def run():
    panel, baseline, fields, events, trajectories, input_manifest = inputs()
    end = endpoints(panel)
    gap_rows, gap_summary = divergence(panel)
    windows, transition_groups, trajectories_annual = transition_analysis(panel, baseline, end, events, trajectories)
    field_periods, field_regions, ai_periods, ai_correlation, field_correlations = disciplinary_analysis(panel, fields, end)
    model_rows, samples, omitted = run_models(panel)

    outputs = {
        "annual_country_output": annual_output(panel), "country_endpoints": end,
        "annual_world_output": world_trend(panel, baseline), "region_income_summary": regional_income(end),
        "growth_divergence_annual": gap_rows, "growth_divergence_summary": gap_summary,
        "model_estimates": model_rows, "model_samples": samples, "model_leave_one_country_out": omitted,
        "income_event_windows": windows, "income_group_comparisons": transition_groups,
        "income_group_annual": trajectories_annual, "field_pooled_shares": field_periods,
        "field_regional_shares": field_regions, "field_economic_rank_associations": field_correlations,
        "ai_pooled_shares": ai_periods, "ai_economic_rank_associations": ai_correlation,
    }
    DATA.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    fingerprints = {}
    for name, records in outputs.items():
        path = DATA / f"{name}.csv"
        write_csv(path, records)
        fingerprints[str(path.relative_to(ROOT))] = {"rows": len(records), "sha256": sha256(path)}
        print(f"{name}: {len(records)} rows")
    chart = FIGURES / "income_transition_windows.png"
    plot_transitions(windows, chart)
    write_json(DATA / "analysis_manifest.json", {
        "phase8_manifest": str(input_manifest.relative_to(ROOT)),
        "phase8_manifest_sha256": sha256(input_manifest),
        "source_period": [STUDY.start, STUDY.stop - 1], "countries": len(end), "country_years": len(panel),
        "models": len({row["model"] for row in model_rows}), "cr2_contrasts": len(model_rows),
        "packages": {"numpy": np.__version__, "scipy": scipy.__version__, "matplotlib": matplotlib.__version__},
        "cash_spent_usd": 0, "api_requests": 0, "tables": fingerprints,
        "figure": {"path": str(chart.relative_to(ROOT)), "sha256": sha256(chart)},
    })


if __name__ == "__main__":
    run()
