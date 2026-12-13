"""Compute and audit the primary-period results for research questions 1–4."""

import csv
import hashlib
from collections import defaultdict
from statistics import mean, median

import duckdb
import numpy as np

from openalex import REPORTS, ROOT, collection_years, country_codes, write_json
from phase3_statistics import SEED, convergence, panel_jackknife, spearman_permutation, stratified_permutation

OUTPUT = ROOT / "outputs/tables/phase3"
PANEL = ROOT / "data/processed/country_year_2016_2024.csv"
LINKS = ROOT / "data/processed/phase2/primary/publication_country.parquet"
PERIODS = ((2016, 2018), (2019, 2021), (2022, 2024))
CATEGORIES = ("domestic", "south_south", "north_south", "unknown")
REGIONS = ("Africa", "Asia", "Latin America")
BASELINE_FIELDS = ("baseline_gdp_per_capita_ppp", "baseline_population", "baseline_scientific_output")
COUNT_FIELDS = {
    "ai_works": "primary_ai_publications_api",
    "national_works": "total_publications_api",
    "world_ai_works": "primary_ai_publications_world_api",
    "world_works": "total_publications_world_api",
    "population_exposure": "population",
    "fractional_ai_works": "ai_primary_fractional_local",
    "international_affiliations": "primary_international_affiliations_local",
    "confirmed_cross_border": "primary_confirmed_cross_border_local",
    "mixed_north_south": "primary_mixed_north_south_local",
    "single_author_multinational_only": "primary_single_author_multinational_only_local",
    "affiliations_incomplete": "primary_affiliations_incomplete_local",
    **{c: f"primary_collaboration_{c}_local" for c in CATEGORIES},
    **{f"local_first_{d}_{v}": f"primary_local_first_{d}_{v}_local"
       for d in ("inclusive", "exclusive") for v in ("numerator", "denominator")},
}
CHANGE_FIELDS = (
    "ai_national_share_pct", "relative_specialization", "ai_per_million", "world_ai_share_pct",
    "domestic_pct", "south_south_pct", "north_south_pct", "unknown_pct",
    "confirmed_cross_border_pct", "inclusive_leadership_pct", "exclusive_leadership_pct",
)


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def export(filename, rows):
    path = OUTPUT / filename
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temporary.replace(path)


def ratio(numerator, denominator, scale=1):
    if numerator is None or denominator in (None, 0):
        return None
    return scale * numerator / denominator


def difference(a, b):
    return a - b if a is not None and b is not None else None


def percent_growth(new, old):
    return difference(ratio(new, old, 100), 100)


def checked_panel():
    data = read_csv(PANEL)
    keys = {(r["country"], int(r["year"])) for r in data}
    if len(data) != len(keys) or keys != {(c, y) for c in country_codes() for y in collection_years()}:
        raise ValueError("The primary-period Phase 2 country-year table is incomplete or duplicated.")
    for row in data:
        row["year"] = int(row["year"])
        for name in COUNT_FIELDS.values():
            cell = row[name]
            row[name] = (float(cell) if name == "ai_primary_fractional_local" else int(cell)) if cell else None
        for name in BASELINE_FIELDS:
            row[name] = float(row[name]) if row[name] else None
        if row["primary_ai_publications_api"] != int(row["ai_primary_local"]):
            raise ValueError("Phase 2 reconciliation failed for the primary AI definition.")
    return sorted(data, key=lambda r: (r["country"], r["year"]))


def metadata(row):
    return {"country": row["country"], "country_name": row["country_name"], "region": row["region"]}


def results(rows):
    counts = {}
    for metric, source in COUNT_FIELDS.items():
        values = [row[source] for row in rows]
        counts[metric] = sum(values) if all(value is not None for value in values) else None
    ai = counts["ai_works"]
    if sum(counts[c] for c in CATEGORIES) != ai:
        raise ValueError("Collaboration categories do not partition the AI publication count.")
    for definition in ("inclusive", "exclusive"):
        numerator = counts[f"local_first_{definition}_numerator"]
        denominator = counts[f"local_first_{definition}_denominator"]
        if not 0 <= numerator <= denominator <= counts["confirmed_cross_border"]:
            raise ValueError("A first-author numerator or denominator is inconsistent.")
    national_share = ratio(ai, counts["national_works"], 100)
    worldwide_share = ratio(counts["world_ai_works"], counts["world_works"], 100)
    return {
        **counts,
        "ai_per_million": ratio(ai, counts["population_exposure"], 1_000_000),
        "world_ai_share_pct": ratio(ai, counts["world_ai_works"], 100),
        "ai_national_share_pct": national_share,
        "ai_world_benchmark_share_pct": worldwide_share,
        "relative_specialization": ratio(national_share, worldwide_share),
        **{f"{c}_pct": ratio(counts[c], ai, 100) for c in CATEGORIES},
        "confirmed_cross_border_pct": ratio(counts["confirmed_cross_border"], ai, 100),
        "any_international_affiliations_pct": ratio(counts["international_affiliations"], ai, 100),
        "mixed_north_south_pct": ratio(counts["mixed_north_south"], ai, 100),
        **{
            f"{d}_leadership_pct": ratio(
                counts[f"local_first_{d}_numerator"], counts[f"local_first_{d}_denominator"], 100
            )
            for d in ("inclusive", "exclusive")
        },
    }


def summarize(panel):
    grouped = defaultdict(list)
    for row in panel:
        grouped[row["country"]].append(row)
    annual, pooled, changes = [], [], []
    for series in grouped.values():
        meta = metadata(series[0])
        years = [results([row]) for row in series]
        for i, (row, record) in enumerate(zip(series, years)):
            annual.append({
                **meta, "year": row["year"], **record,
                "ai_year_over_year_pct": percent_growth(record["ai_works"], years[i - 1]["ai_works"]) if i else None,
            })
        periods = [results([r for r in series if start <= r["year"] <= stop]) for start, stop in PERIODS]
        for (start, stop), record in zip(PERIODS, periods):
            pooled.append({**meta, "period": f"{start}-{stop}", **record})
        early, recent = periods[0], periods[-1]
        first, last = years[0], years[-1]
        elapsed = series[-1]["year"] - series[0]["year"]
        growth_ratio = ratio(last["ai_works"], first["ai_works"])
        changes.append({
            **meta, "income_group": series[0]["baseline_income_group"],
            "ai_2016": first["ai_works"], "ai_2024": last["ai_works"],
            "ai_gain_2016_2024": last["ai_works"] - first["ai_works"],
            "ai_total_growth_pct": percent_growth(last["ai_works"], first["ai_works"]),
            "ai_cagr_pct": 100 * (growth_ratio ** (1 / elapsed) - 1) if growth_ratio is not None else None,
            "pooled_ai_growth_pct": percent_growth(recent["ai_works"], early["ai_works"]),
            **{f"early_{key}": early[key] for key in CHANGE_FIELDS},
            **{f"recent_{key}": recent[key] for key in CHANGE_FIELDS},
            **{f"change_{key}": difference(recent[key], early[key]) for key in CHANGE_FIELDS},
        })
    return annual, pooled, changes


def peer_comparisons(panel, changes):
    profiles = {row["country"]: row for row in panel if row["year"] == 2016}
    codes = sorted(profiles)
    values = np.asarray([[profiles[c][x] for x in BASELINE_FIELDS] for c in codes], dtype=float)
    if not np.all(np.isfinite(values) & (values > 0)):
        raise ValueError("A country has unusable baseline peer data.")
    logged = np.log(values)
    z = dict(zip(codes, (logged - logged.mean(axis=0)) / logged.std(axis=0, ddof=1)))
    profiles_export = [
        {
            **metadata(profiles[c]), "income_group": profiles[c]["baseline_income_group"],
            **{field: profiles[c][field] for field in BASELINE_FIELDS},
            **{f"z_log_{field}": float(v) for field, v in zip(BASELINE_FIELDS, z[c])},
        }
        for c in codes
    ]
    candidates = [p for p in profiles_export if p["region"] != "Africa"]
    africa = [p for p in profiles_export if p["region"] == "Africa"]
    all_pairs, selected = [], []
    changes_by_country = {r["country"]: r for r in changes}
    contrast = (
        "ai_cagr_pct", "change_ai_national_share_pct", "change_relative_specialization",
        "change_south_south_pct", "change_north_south_pct", "change_inclusive_leadership_pct",
    )
    for focus in africa:
        country = focus["country"]
        ranking = []
        for candidate in candidates:
            peer = candidate["country"]
            gaps = z[country] - z[peer]
            rms = float(np.sqrt(np.mean(gaps ** 2)))
            max_gap = float(max(abs(gaps)))
            ranking.append({
                "african_country": country, "african_country_name": focus["country_name"],
                "african_income_group": focus["income_group"],
                "candidate": peer, "candidate_name": candidate["country_name"],
                "candidate_region": candidate["region"], "candidate_income_group": candidate["income_group"],
                "same_income_group": focus["income_group"] == candidate["income_group"],
                "rms_z_gap": rms, "max_abs_z_gap": max_gap,
                "close_on_baseline_screen": rms <= 1 and max_gap <= 1.5,
                **{f"z_gap_{field}": float(gap) for field, gap in zip(BASELINE_FIELDS, gaps)},
            })
        ranking.sort(key=lambda row: (row["rms_z_gap"], row["candidate"]))
        all_pairs.extend(ranking)
        for target in ("All comparison regions", "Asia", "Latin America"):
            match = next((row for row in ranking if row["same_income_group"] and
                          (target == "All comparison regions" or row["candidate_region"] == target)), None)
            focus_change = changes_by_country[country]
            peer_change = changes_by_country[match["candidate"]] if match else {}
            selected.append({
                "african_country": country, "african_country_name": focus["country_name"],
                "income_group": focus["income_group"], "comparison_pool": target,
                "peer_country": match["candidate"] if match else None,
                "peer_country_name": match["candidate_name"] if match else None,
                "rms_z_gap": match["rms_z_gap"] if match else None,
                "max_abs_z_gap": match["max_abs_z_gap"] if match else None,
                "match_status": ("close_on_screen" if match["close_on_baseline_screen"] else "weak_on_screen")
                if match else "no_same_income_candidate",
                **{f"african_{key}": focus_change[key] for key in contrast},
                **{f"peer_{key}": peer_change.get(key) for key in contrast},
                **{f"difference_{key}": difference(focus_change[key], peer_change.get(key)) for key in contrast},
            })
    return profiles_export, all_pairs, selected


def regions_and_tests(pooled, changes):
    region_period = []
    for region in REGIONS:
        for start, end in PERIODS:
            period = f"{start}-{end}"
            selected = [r for r in pooled if r["period"] == period and r["region"] == region]
            region_period.append({
                "region": region, "period": period, "countries": len(selected),
                "median_pooled_ai_works": median(r["ai_works"] for r in selected),
                **{f"mean_{key}": mean(r[key] for r in selected if r[key] is not None) for key in CHANGE_FIELDS},
            })
    contrasts = []
    for field in (
        "ai_cagr_pct", "change_ai_national_share_pct", "change_relative_specialization", "change_domestic_pct",
        "change_south_south_pct", "change_north_south_pct", "change_unknown_pct", "change_inclusive_leadership_pct",
    ):
        complete = [r for r in changes if r[field] is not None]
        africa = [r[field] for r in complete if r["region"] == "Africa"]
        for comparison in ("Asia", "Latin America", "All comparison regions"):
            peers = [r[field] for r in complete if r["region"] != "Africa" and
                     (comparison == "All comparison regions" or r["region"] == comparison)]
            reference = (
                stratified_permutation(complete, field) if comparison == "All comparison regions"
                else (None, None, None)
            )
            n, center, p = reference
            contrasts.append({
                "measure": field, "comparison_region": comparison, "african_countries": len(africa),
                "comparison_countries": len(peers), "africa_mean": mean(africa), "comparison_mean": mean(peers),
                "africa_minus_comparison": mean(africa) - mean(peers), "permutations": n,
                "permutation_reference_center": center, "two_sided_permutation_reference_p": p,
            })
    return region_period, contrasts


def byline_and_partners():
    with duckdb.connect() as db:
        db.read_parquet(str(LINKS)).create_view("links")
        db.execute("""
            CREATE TEMP VIEW primary_links AS
            SELECT *, CASE WHEN year <= 2018 THEN '2016-2018'
                           WHEN year <= 2021 THEN '2019-2021' ELSE '2022-2024' END AS period
            FROM links WHERE ai_primary
        """)
        query = db.execute("""
            SELECT country, 'year' AS time_unit, year::VARCHAR AS time_period, collaboration,
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship) AS confirmed_cross_border,
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship AND first_author_local_inclusive IS NOT NULL) AS inclusive_base,
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship AND first_author_local_inclusive) AS inclusive_n,
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship AND first_author_local_exclusive IS NOT NULL) AS exclusive_base,
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship AND first_author_local_exclusive) AS exclusive_n
            FROM primary_links GROUP BY country, year, collaboration
            UNION ALL
            SELECT country, 'period', period, collaboration,
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship),
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship AND first_author_local_inclusive IS NOT NULL),
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship AND first_author_local_inclusive),
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship AND first_author_local_exclusive IS NOT NULL),
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship AND first_author_local_exclusive)
            FROM primary_links GROUP BY country, period, collaboration
            ORDER BY country, time_unit, time_period, collaboration
        """)
        leadership = []
        for country, unit, time, category, crossborder, inc_d, inc_n, exc_d, exc_n in query.fetchall():
            leadership.append({
                "country": country, "time_unit": unit, "time_period": time, "collaboration": category,
                "confirmed_cross_border": crossborder, "inclusive_numerator": inc_n,
                "inclusive_denominator": inc_d, "inclusive_pct": ratio(inc_n, inc_d, 100),
                "exclusive_numerator": exc_n, "exclusive_denominator": exc_d,
                "exclusive_pct": ratio(exc_n, exc_d, 100),
            })
        q = db.execute("""
            SELECT country, period, partner, count(*) AS observed_affiliation_links,
                count(*) FILTER (WHERE confirmed_cross_border_coauthorship) AS links_on_confirmed_cross_border_works
            FROM primary_links, unnest(foreign_partners) AS t(partner)
            GROUP BY country, period, partner
            ORDER BY country, period, observed_affiliation_links DESC, partner
        """)
        partners = [dict(zip([d[0] for d in q.description], rec)) for rec in q.fetchall()]
    return leadership, partners


def statistical_results(annual, changes):
    rng = np.random.default_rng(SEED)
    associations = []
    for x, y in (
        ("change_ai_national_share_pct", "change_inclusive_leadership_pct"),
        ("ai_cagr_pct", "change_ai_national_share_pct"),
        ("ai_cagr_pct", "change_inclusive_leadership_pct"),
    ):
        complete = [r for r in changes if r[x] is not None and r[y] is not None]
        association = spearman_permutation([r[x] for r in complete], [r[y] for r in complete], rng)
        associations.append({"x": x, "y": y, **association})
    convergence_result = convergence([r["early_relative_specialization"] for r in changes],
                                     [r["recent_relative_specialization"] for r in changes], rng)
    panels = [panel_jackknife(annual, metric) for metric in ("ai_national_share_pct", "inclusive_leadership_pct")]

    return associations, convergence_result, panels


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    panel = checked_panel()
    annual, pooled, changes = summarize(panel)
    profiles, all_pairs, matches = peer_comparisons(panel, changes)
    region_period, regional_comparisons = regions_and_tests(pooled, changes)
    leadership, partners = byline_and_partners()
    associations, convergence_result, panels = statistical_results(annual, changes)

    tables = {
        "annual_metrics": annual, "pooled_period_metrics": pooled, "country_changes": changes,
        "baseline_profiles": profiles, "peer_distances": all_pairs, "peer_comparisons": matches,
        "regional_period_summary": region_period, "regional_change_comparisons": regional_comparisons,
        "leadership_by_collaboration": leadership, "foreign_partner_links": partners,
        "country_level_correlations": associations, "country_cluster_panel_models": panels,
        "specialization_convergence": [convergence_result],
    }
    for filename, rows in tables.items():
        export(f"{filename}.csv", rows)
    write_json(REPORTS / "phase3_run_manifest.json", {
        "research_years": list(collection_years()), "countries": country_codes(),
        "seed": SEED, "cash_spend_usd": 0, "openalex_data_requests": 0,
        "input_country_year_rows": len(panel),
        "input_sha256": {
            str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in (PANEL, LINKS)
        },
        "table_rows": {name: len(rows) for name, rows in tables.items()},
    })
    print(f"Wrote {len(tables)} Phase 3 result tables for {len(changes)} countries.")


if __name__ == "__main__":
    main()
