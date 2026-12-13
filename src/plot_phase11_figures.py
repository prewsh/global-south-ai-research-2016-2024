"""Render publication figures from the frozen Phase 9 and 10 results."""

from collections import Counter
from textwrap import fill

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator, PercentFormatter

from build_phase11_tables import REGIONS, benchmark_rows, source
from openalex import ROOT

OUT = ROOT / "outputs/figures/phase11"
INK = "#182634"
GRAY = "#576572"
BLUE = "#0072B2"
ORANGE = "#B44C1C"
TEAL = "#007B65"
REGION_COLORS = dict(zip(REGIONS, (BLUE, ORANGE, TEAL)))
ZERO = "#70808b"
GRID = "#e1e8ed"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.labelsize": 9, "axes.titlesize": 11,
    "axes.labelcolor": INK, "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": ZERO, "xtick.color": INK, "ytick.color": INK, "text.color": INK,
    "figure.facecolor": "white", "pdf.fonttype": 42, "svg.fonttype": "none",
    "svg.hashsalt": "global-south-science-2015-2024", "axes.axisbelow": True,
})


def heading(fig, title, detail):
    fig.text(.035, .96, title, fontsize=15, fontweight="bold", va="top")
    fig.text(.035, .905, detail, color=GRAY, fontsize=9, va="top")


def benchmark_figure():
    fig, axes = plt.subplots(1, 3, sharex=True, figsize=(9.5, 4.3))
    fig.subplots_adjust(left=.115, right=.98, top=.74, bottom=.17, wspace=.66)
    heading(fig, "Publication intensity grew in all 18 countries",
            "Annual compound growth over matching OpenAlex and Scopus periods")
    for ax, region in zip(axes, REGIONS):
        rows = sorted((r for r in benchmark_rows() if r["region"] == region),
                      key=lambda r: float(r["external_intensity_cagr_pct"]))
        for pos, row in enumerate(rows):
            oa = float(row["openalex_intensity_cagr_pct"])
            ex = float(row["external_intensity_cagr_pct"])
            ax.plot([oa, ex], [pos, pos], color=GRID, linewidth=2, zorder=1)
            ax.scatter(oa, pos, color=BLUE, s=35, zorder=3)
            ax.scatter(ex, pos, color=ORANGE, marker="D", s=24, zorder=2)
        ax.set_title(region, loc="left", fontweight="bold")
        ax.set_yticks(range(len(rows)), [r["country"] + ("*" if r["year_end"] == "2023" else "") for r in rows])
        ax.set_xlim(0, 34)
        ax.set_xticks((0, 10, 20, 30))
        ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        ax.grid(axis="x", color=GRID, linewidth=.65)
        ax.tick_params(axis="y", length=0)
        ax.spines["left"].set_visible(False)
    fig.legend(handles=[
        Line2D([], [], marker="o", color=BLUE, linestyle="none", label="OpenAlex"),
        Line2D([], [], marker="D", color=ORANGE, linestyle="none", label="NSF/Scopus"),
    ], loc="upper left", bbox_to_anchor=(.024, .869), frameon=False, ncols=2)
    fig.text(.035, .055, "* Comparison ends in 2023. All other comparisons end in 2024. All start in 2015.", color=GRAY)
    return fig


def divergence_figure():
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.8, 4.7), gridspec_kw={"width_ratios": [1.15, 1]})
    fig.subplots_adjust(left=.08, right=.96, top=.77, bottom=.19, wspace=.53)
    heading(fig, "Publishing and the economy can move in different directions",
            "Country trajectories over the decade and annual growth categories")
    rows = source("phase9/country_endpoints.csv")
    left.axvline(0, color=ZERO, linewidth=.9)
    left.axhline(0, color=ZERO, linewidth=.9)
    for region, marker in zip(REGIONS, ("o", "s", "^")):
        selected = [r for r in rows if r["region"] == region]
        left.scatter([float(r["real_gdp_per_capita_ppp_cagr_pct"]) for r in selected],
                     [float(r["research_intensity_cagr_pct"]) for r in selected],
                     color=REGION_COLORS[region], marker=marker, label=region, s=33)
    for code, offset in (("NG", (6, 2)), ("ID", (5, -4))):
        row = next(r for r in rows if r["iso2"] == code)
        point = (float(row["real_gdp_per_capita_ppp_cagr_pct"]), float(row["research_intensity_cagr_pct"]))
        left.annotate(row["country"], point, xytext=offset, textcoords="offset points", fontsize=8)
    left.set_title("A   Country CAGRs, 2015–2024", loc="left", fontweight="bold")
    left.set_xlabel("Real GDP/person CAGR")
    left.set_ylabel("Publications per million CAGR")
    for axis in (left.xaxis, left.yaxis):
        axis.set_major_formatter(PercentFormatter(100, decimals=0))
    left.set_xlim(-2.3, 6.4)
    left.set_ylim(-2, 36)
    left.legend(loc="upper left", frameon=False, fontsize=7.5)
    counts = Counter(r["main_0_5_pp"] for r in source("phase9/growth_divergence_annual.csv"))
    categories = (
        ("Both grow", "economy_grows_research_grows", BLUE),
        ("Economy falls,\nresearch grows", "economy_contracts_research_grows", ORANGE),
        ("Economy grows,\nresearch falls", "economy_grows_research_contracts", ORANGE),
        ("Both fall", "economy_contracts_research_contracts", BLUE),
        ("At least one\nnear zero", "neutral_on_at_least_one_axis", "#858e97"),
    )
    for n, (label, key, color) in enumerate(categories):
        right.barh(n, counts[key], color=color, height=.58)
        right.text(counts[key] + 2.7, n, str(counts[key]), va="center")
    right.set_yticks(range(len(categories)), [row[0] for row in categories])
    right.invert_yaxis()
    right.set_xlim(0, 125)
    right.set_xlabel("Country-years (180 total)")
    right.set_title("B   Annual growth categories", loc="left", fontweight="bold")
    right.tick_params(axis="y", length=0)
    right.grid(axis="x", color=GRID, linewidth=.65)
    right.spines["left"].set_visible(False)
    fig.text(.035, .04, "Near zero is within ±0.5%. Annual comparisons use prior-year values, including 2014 for 2015.", color=GRAY)
    return fig


def model_figure():
    selected = {
        "gdp_levels_lag0_full": "GDP/person, levels",
        "gdp_levels_lag1_full": "GDP/person, levels, lag 1",
        "gdp_levels_lag2_full": "GDP/person, levels, lag 2",
        "gdp_changes_lag0_full": "GDP/person, changes",
        "gdp_changes_lag1_full": "GDP/person, changes, lag 1",
        "gdp_changes_lag2_full": "GDP/person, changes, lag 2",
        "gni_levels": "Real GNI/person, levels",
        "gni_changes": "Real GNI/person, changes",
        "fractional_intensity_changes_lag0": "Fractional intensity, GDP changes",
        "article_intensity_changes_lag0": "Article intensity, GDP changes",
        "stable_venue_changes": "Stable venues, GDP changes",
        "gdp_levels_country_trends": "GDP/person, country trends",
    }
    rows = {r["model"]: r for r in source("phase10/statistical_sensitivity.csv")}
    fig, ax = plt.subplots(figsize=(8.2, 6.0))
    fig.subplots_adjust(left=.45, right=.96, top=.83, bottom=.153)
    heading(fig, "Estimated economic associations vary by specification",
            "Selected slopes and country-clustered 95% intervals")
    ax.axvline(0, color=ZERO, linewidth=1, linestyle="--")
    labels = []
    for pos, (key, label) in enumerate(selected.items()):
        row = rows[key]
        value, low, high = [float(row[k]) for k in ("estimate", "ci_low", "ci_high")]
        color = BLUE if pos < 6 else TEAL
        ax.errorbar(value, pos, xerr=[[value - low], [high - value]], marker="o" if pos < 6 else "s",
                    markersize=4.5, color=color, linewidth=1.25, capsize=2.5)
        labels.append(f"{label}  (N={row['observations']})")
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlabel("Estimated slope")
    ax.tick_params(axis="y", length=0)
    ax.grid(axis="x", color=GRID, linewidth=.65)
    ax.spines["left"].set_visible(False)
    fig.text(.035, .05, "Intervals use CR2 with Satterthwaite degrees of freedom. N counts country-years.", color=GRAY)
    return fig


def transition_figure():
    fig, axes = plt.subplots(2, 4, sharex=True, sharey=True, figsize=(9.8, 5.3))
    fig.subplots_adjust(left=.086, right=.985, top=.74, bottom=.16, hspace=.57, wspace=.26)
    heading(fig, "Publication intensity around income-group changes",
            "Eight July events indexed to publication intensity in the year before each change")
    rows = source("phase9/income_event_windows.csv")
    events = sorted({(r["event_year"], r["country"], r["direction"], r["boundary_event"]) for r in rows})
    for ax, (year, country, direction, boundary) in zip(axes.flat, events, strict=True):
        group = sorted((r for r in rows if r["country"] == country and r["event_year"] == year),
                       key=lambda r: int(r["relative_year"]))
        years = [int(r["relative_year"]) for r in group]
        for field, options in (
            ("stable_country_median_index", {"color": ZERO, "linestyle": "--", "linewidth": 1.1}),
            ("research_intensity_index_prior_year_100", {"color": BLUE if direction == "up" else ORANGE,
                                                       "marker": "o" if direction == "up" else "v",
                                                       "markersize": 3.4, "linewidth": 1.3}),
        ):
            ax.plot(years, [float(r[field]) if r[field] else float("nan") for r in group], **options)
        ax.axvline(0, color=GRID, linewidth=1.1)
        ax.set_title(f"{country} {year}{'*' if boundary == 'True' else ''}", loc="left", pad=5, fontsize=9)
        ax.set_xticks((-2, -1, 0, 1, 2))
        ax.grid(axis="y", color=GRID, linewidth=.55)
        ax.yaxis.set_major_locator(MaxNLocator(4))
    fig.supxlabel("Years relative to July classification change", y=.083, fontsize=9)
    fig.supylabel("Prior year = 100", x=.018, fontsize=9)
    fig.legend(handles=[
        Line2D([], [], color=BLUE, marker="o", label="Upgrade"),
        Line2D([], [], color=ORANGE, marker="v", label="Downgrade"),
        Line2D([], [], color=ZERO, linestyle="--", label="Median of stable countries"),
    ], loc="upper left", bbox_to_anchor=(.024, .864), frameon=False, ncols=3)
    fig.text(.035, .025, "* Event at the July 2015 baseline. Some windows overlap or extend beyond the study.", color=GRAY)
    return fig


def specialization_figure():
    fig, (left, right) = plt.subplots(1, 2, figsize=(9.6, 4.8), gridspec_kw={"width_ratios": [1.15, 1]})
    fig.subplots_adjust(left=.25, right=.96, bottom=.24, top=.75, wspace=.48)
    heading(fig, "National AI shares rose more often than relative specialization",
            "Changes in field composition and sensitivity to alternative AI definitions")
    fields = sorted([r for r in source("phase10/field_share_sensitivity.csv") if r["sample"] == "all_18"],
                    key=lambda r: float(r["shift_pp"]))
    for pos, row in enumerate(fields[:3] + fields[-3:]):
        shift = float(row["shift_pp"])
        left.barh(pos, shift, color=TEAL if shift > 0 else ORANGE, height=.65)
    left.set_yticks(range(6), [fill(r["field_name"].replace(" and ", " & "), width=27) for r in fields[:3] + fields[-3:]])
    left.axvline(0, linewidth=.8, color=ZERO)
    left.set_title("A   Largest field-share changes", loc="left", fontweight="bold")
    left.set_xlabel("Percentage points")
    left.set_xlim(-3.1, 3.0)
    left.grid(axis="x", color=GRID, linewidth=.65)
    labels = {"whole_primary": "Primary", "whole_strict": "Strict", "article_primary": "Articles",
              "fractional_primary": "Fractional"}
    selected = [r for r in source("phase10/ai_definition_summary.csv") if not r["excluded_country"]]
    for pos, row in enumerate(selected):
        right.bar(pos - .19, int(row["national_ai_share_increased"]), width=.32, color=BLUE)
        right.bar(pos + .19, int(row["relative_ai_specialization_increased"]), width=.32, color="#e3f1ec", edgecolor=TEAL, hatch="///")
    right.set_title("B   Countries with increases", loc="left", fontweight="bold")
    right.set_ylabel("Countries (18 total)")
    right.set_ylim(0, 19)
    right.set_yticks((0, 6, 12, 18))
    right.set_xticks(range(4), [labels[r["definition"]] for r in selected], fontsize=8)
    right.grid(axis="y", color=GRID, linewidth=.65)
    right.legend(handles=[plt.Rectangle((0, 0), 1, 1, facecolor=BLUE, label="National AI share"),
                          plt.Rectangle((0, 0), 1, 1, facecolor="#e3f1ec", edgecolor=TEAL, hatch="///", label="Relative specialization")],
                 loc="upper left", bbox_to_anchor=(-.045, -.12), frameon=False, fontsize=8)
    fig.text(.035, .043, "Fields compare pooled 2015–2017 and 2022–2024. AI measures compare 2015 with 2024.", color=GRAY)
    return fig


def coverage_figure():
    fig, axes = plt.subplots(1, 2, sharey=True, figsize=(8.8, 4.4))
    fig.subplots_adjust(left=.12, right=.975, top=.72, bottom=.19, wspace=.20)
    heading(fig, "Growth estimates depend on which venues are counted",
            "Annual publication counts indexed to 2015 for Indonesia and Nigeria")
    primary = source("phase10/coverage/coverage_annual.csv")
    external = source("phase10/external_annual_validation.csv")
    for ax, (code, iso3, country) in zip(axes, (("ID", "IDN", "Indonesia"), ("NG", "NGA", "Nigeria"))):
        own = sorted((r for r in primary if r["iso2"] == code), key=lambda r: int(r["year"]))
        scopus = [r for r in external if r["iso3"] == iso3 and r["preferred_whole_benchmark"] == "True"]
        years = [int(r["year"]) for r in own]
        for field, color, line, label in (
            ("live_science", BLUE, "-", "OpenAlex, all eligible venues"),
            ("stable_2015_top_venue_publications", TEAL, ":", "OpenAlex, stable 2015 top venues"),
        ):
            start = float(own[0][field])
            ax.plot(years, [100 * float(r[field]) / start for r in own], color=color, linestyle=line,
                    label=label, linewidth=2.0)
        ax.plot([int(r["year"]) for r in scopus], [float(r["external_index_at_first_year_100"]) for r in scopus],
                color=ORANGE, linestyle="--", label="NSF/Scopus, whole counts", linewidth=1.75)
        ax.set_yscale("log", base=2)
        ax.set_yticks((50, 100, 200, 400, 800, 1200), ["50", "100", "200", "400", "800", "1,200"])
        ax.set_ylim(43, 1250)
        ax.set_xticks((2015, 2018, 2021, 2024))
        ax.grid(axis="y", color=GRID, linewidth=.65)
        ax.set_title(country, loc="left", fontweight="bold")
    axes[0].set_ylabel("2015 = 100 (log scale)")
    fig.legend(*axes[0].get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(.025, .858), ncols=3,
               frameon=False, fontsize=8)
    fig.text(.035, .05, "Stable venues ranked near the top in 2015 and have records in every study year.", color=GRAY)
    return fig


FIGURES = {
    "01_matched_publication_growth": benchmark_figure,
    "02_economic_divergence": divergence_figure,
    "03_economic_model_sensitivity": model_figure,
    "04_income_transitions": transition_figure,
    "05_research_specialization": specialization_figure,
    "S1_indonesia_nigeria_coverage": coverage_figure,
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, plot in FIGURES.items():
        fig = plot()
        fig.savefig(OUT / f"{name}.pdf", metadata={"Title": name, "CreationDate": None})
        svg = OUT / f"{name}.svg"
        fig.savefig(svg, metadata={"Title": name, "Date": None})
        lines = svg.read_text(encoding="utf-8").splitlines()
        svg.write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")
        fig.savefig(OUT / f"{name}.png", dpi=400)
        plt.close(fig)


if __name__ == "__main__":
    main()
