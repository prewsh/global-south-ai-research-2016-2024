"""Render the six paper figures as editable SVG, vector PDF, and 400-dpi PNG."""

import hashlib
import json
from collections import Counter

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pycountry
from matplotlib.colors import PowerNorm
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter, MultipleLocator

from analyze_phase3 import read_csv
from build_final_tables import FINAL, REPORTS, ROOT, TABLES
from openalex import write_json

OUT = ROOT / "outputs/figures/phase5"
INK = "#182731"
MUTED = "#495d6c"
GRID = "#dce4e8"
EARLY = "#536376"
LATE = "#087c77"
REGION_STYLE = {"Africa": ("#a13d31", "o"), "Asia": ("#176b87", "s"), "Latin America": ("#4b702b", "^")}
LINE = ("#087c77", "#aa4837", "#3c62a1", "#74568a", "#587523")
MARKERS = ("o", "s", "D", "^", "v")
GROUPS = (
    ("Africa", ("EG", "KE", "NG", "ZA")),
    ("Asia", ("BD", "ID", "MY", "PK", "VN")),
    ("Latin America", ("BR", "CO", "MX")),
)
ORDER = tuple(code for _, codes in GROUPS for code in codes)
COLLABORATION = (
    ("domestic", "Domestic", "#385a71"), ("south_south", "South-South", "#147e74"),
    ("north_south", "North-South", "#c46a3c"), ("unknown", "Unknown", "#d4dce0"),
)
FILE_NAMES = (
    "figure_01_ai_publication_growth", "figure_02_ai_specialization",
    "figure_03_collaboration_patterns", "figure_04_first_author_leadership",
    "figure_05_specialization_and_leadership", "figure_06_foreign_partners",
)


def setup():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9,
        "text.color": INK, "axes.labelcolor": INK, "axes.titlesize": 11,
        "xtick.color": MUTED, "ytick.color": INK, "axes.edgecolor": GRID,
        "axes.unicode_minus": False, "axes.linewidth": 0.75,
        "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "global-south-research",
        "figure.facecolor": "white", "savefig.facecolor": "white",
    })


def header(fig, title, subtitle, footer):
    fig.text(0.07, 0.965, title, fontsize=18, weight="bold", va="top")
    fig.text(0.07, 0.899, subtitle, fontsize=9.2, color=MUTED, va="top")
    fig.text(0.07, 0.036, footer, fontsize=8.0, color=MUTED, va="bottom", linespacing=1.4)


def style(ax, grid_axis="x"):
    ax.set_axisbelow(True)
    ax.grid(axis=grid_axis, color=GRID, linewidth=0.65)
    for spine in ("top", "right", "left"):
        ax.spines[spine].set_visible(False)
    ax.tick_params(length=0)


def interval_legend(fig, y=0.12):
    items = [
        Line2D([], [], linestyle="none", marker="o", markerfacecolor="white", markeredgecolor=EARLY,
               markeredgewidth=1.5, markersize=6, label="2016-2018"),
        Line2D([], [], linestyle="none", marker="o", markerfacecolor=LATE, markeredgecolor=LATE,
               markersize=6, label="2022-2024"),
    ]
    fig.legend(handles=items, loc="lower center", bbox_to_anchor=(0.52, y), ncols=2, frameon=False)


def country_axis(ax, names):
    ax.set_yticks(range(len(ORDER)), [names[code] for code in ORDER])
    ax.set_ylim(len(ORDER) - 0.5, -0.5)
    for boundary in (3.5, 8.5):
        ax.axhline(boundary, color=GRID, linewidth=0.8, zorder=0)


def clean_shared_labels(ax):
    ax.tick_params(axis="y", labelleft=False)
    for boundary in (3.5, 8.5):
        ax.axhline(boundary, color=GRID, linewidth=0.8, zorder=0)


def save(fig, filename):
    OUT.mkdir(parents=True, exist_ok=True)
    svg_path = OUT / f"{filename}.svg"
    fig.savefig(svg_path, metadata={"Date": None})
    # Matplotlib leaves trailing spaces in multiline SVG path attributes.
    svg_lines = svg_path.read_bytes().splitlines()
    svg_path.write_bytes(b"\n".join(line.rstrip(b" \t") for line in svg_lines) + b"\n")
    fig.savefig(OUT / f"{filename}.pdf", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(OUT / f"{filename}.png", dpi=400)
    plt.close(fig)


def growth(annual, names):
    fig, axes = plt.subplots(1, 3, figsize=(11.1, 4.8), sharey=True)
    fig.subplots_adjust(left=0.10, right=0.965, top=0.78, bottom=0.30, wspace=0.13)
    header(fig, "AI publication growth", "National output by region, 2016-2024",
           "Primary AI definition. A shared publication counts once in each represented country. Vertical scale is logarithmic.")
    for ax, (region, codes) in zip(axes, GROUPS):
        style(ax, "y")
        for color, mark, code in zip(LINE, MARKERS, codes):
            rows = [row for row in annual if row["country"] == code]
            ax.plot([int(r["year"]) for r in rows], [int(r["ai_works"]) for r in rows],
                    color=color, linewidth=1.8, marker=mark, markersize=3.5, markevery=2, label=names[code])
        ax.set_title(region, loc="left", weight="bold", pad=8)
        ax.set_yscale("log")
        ax.set_ylim(22, 22000)
        ax.set_yticks([30, 100, 300, 1000, 3000, 10000])
        ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{int(value):,}"))
        ax.minorticks_off()
        ax.set_xticks([2016, 2018, 2020, 2022, 2024])
        ax.tick_params(axis="x", labelsize=8.0)
        ax.legend(loc="upper left", bbox_to_anchor=(-0.04, -0.15), ncols=2, fontsize=8,
                  frameon=False, columnspacing=1.1, handlelength=1.65)
    axes[0].set_ylabel("AI publications (log scale)")
    save(fig, FILE_NAMES[0])


def two_period_points(ax, early, late, field):
    before = [float(early[c][field]) for c in ORDER]
    after = [float(late[c][field]) for c in ORDER]
    y = np.arange(len(ORDER))
    ax.hlines(y, before, after, color="#9aaab4", linewidth=1.55, zorder=2)
    ax.scatter(before, y, marker="o", s=31, facecolor="white", edgecolor=EARLY, linewidth=1.3, zorder=3)
    ax.scatter(after, y, marker="o", s=28, color=LATE, linewidth=0.7, edgecolor="white", zorder=4)


def specialization(early, late, names):
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 6.1), sharey=True)
    fig.subplots_adjust(left=0.155, right=0.962, top=0.80, bottom=0.22, wspace=0.17)
    header(fig, "AI research specialization", "National AI share and the worldwide benchmark in two pooled periods",
           "Within each period, counts were pooled before division. Relative specialization equals the national share divided by the worldwide share.")
    for ax in axes:
        style(ax)
    two_period_points(axes[0], early, late, "ai_national_share_pct")
    two_period_points(axes[1], early, late, "relative_specialization")
    country_axis(axes[0], names)
    clean_shared_labels(axes[1])
    axes[0].set_title("AI share of national research (%)", loc="left", weight="bold")
    axes[0].set_xlim(0, 7.5)
    axes[0].xaxis.set_major_locator(MultipleLocator(1.5))
    axes[1].set_title("Relative AI specialization", loc="left", weight="bold")
    axes[1].axvline(1, color="#6e7b86", linewidth=1.3, linestyle="--", zorder=1)
    axes[1].text(1.04, -0.32, "World = 1", color=MUTED, fontsize=8.0, va="top")
    axes[1].set_xlim(0, 2.6)
    axes[1].xaxis.set_major_locator(MultipleLocator(0.5))
    interval_legend(fig)
    save(fig, FILE_NAMES[1])


def collaboration(early, late, names):
    fig, axes = plt.subplots(1, 2, figsize=(10.45, 6.1), sharey=True)
    fig.subplots_adjust(left=0.15, right=0.97, top=0.80, bottom=0.22, wspace=0.11)
    header(fig, "Collaboration patterns", "Percentage of primary AI publications by country and period",
           "Unknown affiliation status stays in the denominator. North-South includes works with both Northern and Southern partners.")
    y = np.arange(len(ORDER))
    for ax, (period, data) in zip(axes, (("2016-2018", early), ("2022-2024", late))):
        style(ax)
        left = np.zeros(len(ORDER))
        for key, _, color in COLLABORATION:
            share = np.array([float(data[c][f"{key}_pct"]) for c in ORDER])
            ax.barh(y, share, left=left, height=0.70, color=color, linewidth=0, zorder=2)
            left += share
        if not np.allclose(left, 100):
            raise ValueError("Collaboration shares do not add to 100%.")
        ax.set_xlim(0, 100)
        ax.xaxis.set_major_locator(MultipleLocator(25))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}%"))
        ax.set_title(period, loc="left", weight="bold")
    country_axis(axes[0], names)
    clean_shared_labels(axes[1])
    fig.legend(handles=[Patch(facecolor=color, label=label) for _, label, color in COLLABORATION],
               loc="lower center", bbox_to_anchor=(0.52, 0.12), ncols=4, frameon=False)
    save(fig, FILE_NAMES[2])


def leadership(early, late, names):
    fig, (ax, side) = plt.subplots(1, 2, figsize=(9.1, 6.1), sharey=True,
                                  gridspec_kw={"width_ratios": [6, 1.55]})
    fig.subplots_adjust(left=0.18, right=0.95, top=0.8, bottom=0.22, wspace=0.12)
    header(fig, "Local first authorship in international AI research",
           "Share with a focal-country affiliation on the first author",
           "Base: confirmed cross-border publications with known inclusive first-author status. Multiple institutional affiliations are allowed.")
    style(ax)
    ax.set_xlim(20, 85)
    ax.set_xticks([20, 30, 40, 50, 60, 70, 80])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:g}%"))
    ax.set_title("Local first-author share", loc="left", weight="bold")
    two_period_points(ax, early, late, "inclusive_leadership_pct")
    country_axis(ax, names)
    side.set_title("Change (pp)", loc="center", weight="bold")
    clean_shared_labels(side)
    side.set_xticks([])
    side.tick_params(axis="y", left=False)
    side.spines[:].set_visible(False)
    for i, c in enumerate(ORDER):
        delta = float(late[c]["inclusive_leadership_pct"]) - float(early[c]["inclusive_leadership_pct"])
        side.text(0.5, i, f"{delta:+.1f}", transform=side.get_yaxis_transform(), va="center", ha="center",
                  color=REGION_STYLE["Africa"][0] if c in GROUPS[0][1] else MUTED)
    interval_legend(fig)
    save(fig, FILE_NAMES[3])


def specialization_leadership(changes):
    fig, ax = plt.subplots(figsize=(8.9, 5.6))
    fig.subplots_adjust(left=0.14, right=0.96, top=0.79, bottom=0.25)
    header(fig, "Changes in AI specialization and local first authorship",
           "Each point is one country, comparing 2016-2018 with 2022-2024",
           "Changes are in percentage points. First authorship uses confirmed cross-border work with known first-author status.")
    style(ax, "both")
    ax.axhline(0, color="#7b8d99", linewidth=1.05, zorder=2)
    ax.axvline(0, color="#7b8d99", linewidth=1.05, zorder=2)
    offsets = {
        "BD": (-7, 6), "BR": (5, 6), "CO": (5, -11), "EG": (-6, 10),
        "ID": (7, 7), "KE": (6, -7), "MX": (6, 5), "MY": (5, 6),
        "NG": (6, 9), "PK": (6, 6), "VN": (7, -10), "ZA": (6, -11),
    }
    for r in changes:
        x = float(r["change_ai_national_share_pct"])
        y = float(r["change_inclusive_leadership_pct"])
        color, marker = REGION_STYLE[r["region"]]
        ax.scatter(x, y, color=color, marker=marker, s=42, edgecolor="white", linewidth=0.65, zorder=3)
        dx, dy = offsets[r["country"]]
        ax.annotate(r["country"], (x, y), xytext=(dx, dy), textcoords="offset points",
                    ha="right" if dx < 0 else "left", va="center", size=8.4, weight="bold", color=color)
    ax.margins(x=0.10, y=0.14)
    ax.xaxis.set_major_locator(MultipleLocator(1))
    ax.yaxis.set_major_locator(MultipleLocator(5))
    ax.set_xlabel("Change in AI share of national research (pp)", labelpad=7)
    ax.set_ylabel("Change in local first-author share (pp)", labelpad=10)
    fig.legend(handles=[Line2D([], [], linestyle="none", marker=symbol, color=color, label=region, markersize=6)
                        for region, (color, symbol) in REGION_STYLE.items()], frameon=False, ncols=3,
               loc="lower center", bbox_to_anchor=(0.54, 0.103))
    save(fig, FILE_NAMES[4])


def short_name(code):
    special = {"US": "United States", "GB": "United Kingdom", "CN": "China", "IR": "Iran",
               "KR": "South Korea", "VN": "Vietnam", "TR": "Turkey", "TW": "Taiwan"}
    if code in special:
        return special[code]
    entry = pycountry.countries.get(alpha_2=code)
    return entry.name if entry else code


def partner_heatmap(names):
    link_rows = read_csv(TABLES / "phase3/foreign_partner_links.csv")
    counts = Counter({(r["country"], r["partner"]): int(r["observed_affiliation_links"])
                      for r in link_rows if r["period"] == "2022-2024"})
    totals = Counter()
    for (_, partner), n in counts.items():
        totals[partner] += n
    selected = sorted(totals, key=lambda partner: (-totals[partner], partner))[:12]
    body = np.array([[counts[country, partner] for partner in selected] for country in ORDER], dtype=float)
    for i, country in enumerate(ORDER):
        if country in selected:
            body[i, selected.index(country)] = np.nan
    fig, ax = plt.subplots(figsize=(11.0, 6.7))
    fig.subplots_adjust(left=0.14, right=0.89, top=0.805, bottom=0.28)
    header(fig, "Leading foreign research partners", "Primary AI publications with a recorded foreign affiliation, 2022-2024",
           "Columns show the 12 highest-volume partners across the focal countries. A work can count for multiple partners. A dash marks the focal country itself.")
    transform = PowerNorm(gamma=0.48, vmin=0, vmax=float(np.nanmax(body)))
    cmap = matplotlib.colormaps["Blues"].copy()
    cmap.set_bad("#e1e8ed")
    picture = ax.imshow(body, cmap=cmap, norm=transform, aspect="auto")
    for (r, c), n in np.ndenumerate(body):
        label = "-" if np.isnan(n) else f"{int(n):,}"
        ax.text(c, r, label, ha="center", va="center", fontsize=7.4,
                color="white" if not np.isnan(n) and transform(n) > 0.64 else INK)
    ax.set_yticks(range(len(ORDER)), [names[c] for c in ORDER])
    ax.set_xticks(range(len(selected)), [short_name(c) for c in selected], rotation=41, ha="right")
    ax.tick_params(length=0)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for boundary in (3.5, 8.5):
        ax.axhline(boundary, color="white", linewidth=1.1)
    cax = fig.add_axes([0.91, 0.36, 0.015, 0.36])
    bar = fig.colorbar(picture, cax=cax)
    bar.set_ticks([0, 100, 500, 1000, int(np.nanmax(body))])
    bar.ax.yaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{int(value):,}"))
    bar.ax.tick_params(labelsize=7.4, length=0)
    bar.set_label("Publication links", fontsize=8.3)
    bar.outline.set_visible(False)
    save(fig, FILE_NAMES[5])


def main():
    setup()
    annual = read_csv(FINAL / "support_annual_metrics.csv")
    pooled = read_csv(FINAL / "support_pooled_period_metrics.csv")
    changes = read_csv(FINAL / "support_country_changes.csv")
    names = {r["country"]: r["country_name"] for r in changes}
    early = {r["country"]: r for r in pooled if r["period"] == "2016-2018"}
    late = {r["country"]: r for r in pooled if r["period"] == "2022-2024"}
    growth(annual, names)
    specialization(early, late, names)
    collaboration(early, late, names)
    leadership(early, late, names)
    specialization_leadership(changes)
    partner_heatmap(names)
    manifest_file = REPORTS / "phase5_run_manifest.json"
    manifest = json.loads(manifest_file.read_text())
    manifest["figure_sha256"] = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for name in FILE_NAMES
        for ext in manifest["figure_formats"]
        for p in [OUT / f"{name}.{ext}"]
    }
    write_json(manifest_file, manifest)
    print("Rendered six final figures as SVG, PDF, and 400-dpi PNG.")


if __name__ == "__main__":
    main()
