"""Matched bibliometric validation and growth-divergence sensitivity."""

from collections import Counter, defaultdict
from itertools import product
from statistics import mean, median

from scipy.stats import spearmanr

from build_phase6_baseline import STUDY, read_csv
from build_phase8_panel import DATA as PHASE8, difference, growth, ratio
from openalex import ROOT
from phase9_descriptives import compound_growth, growth_category

PHASE7 = ROOT / "data/phase7"
EXTERNAL = PHASE7 / "external_publication_benchmarks.csv"
NSF_LATEST = "NSF_2026_S17"
NSF_WHOLE = "NSF_SDISC-21"
NSF_FRACTIONAL = "NSF_SDISC-6"
OPPOSITE = {"economy_contracts_research_grows", "economy_grows_research_contracts"}
MEASURES = {
    "whole_intensity": ("science_publications", "population", 1_000_000),
    "whole_count": ("science_publications", None, 1),
    "fractional_count": ("fractional_science_publications", None, 1),
    "fractional_intensity": ("fractional_science_publications", "population", 1_000_000),
    "article_count": ("articles_publications", None, 1),
    "article_intensity": ("articles_publications", "population", 1_000_000),
    "global_share": ("science_publications", "world_science_publications", 100),
    "fractional_global_share": ("fractional_science_publications", "world_fractional_science_publications", 100),
}
ECONOMY = {
    "real_gdp_per_capita_ppp": "real_gdp_per_capita_ppp_growth_pct",
    "published_real_gdp_per_capita_growth": "real_gdp_per_capita_growth",
    "real_gni_per_capita": "real_gni_per_capita_growth_pct",
    "aggregate_real_gdp": "real_gdp_growth",
}


def rank_correlation(xs, ys):
    if len(xs) < 3 or len(set(xs)) < 2 or len(set(ys)) < 2:
        return None
    return float(spearmanr(xs, ys).statistic)


def observation(row, measure):
    numerator, denominator, scale = MEASURES[measure]
    if denominator is None:
        return row.get(numerator)
    return ratio(row.get(numerator), row.get(denominator), scale)


def compare_external(panel, baseline):
    sources = defaultdict(dict)
    for row in read_csv(EXTERNAL):
        if row["publications"]:
            sources[row["scope"], row["source"]][int(row["year"])] = float(row["publications"])
    for row in read_csv(PHASE7 / "cset_ai_benchmark.csv"):
        if row["complete"] == "True":
            sources[row["iso3"], "CSET_AI"][int(row["year"])] = float(row["cset_all_ai_articles"])

    key = {(r["iso3"], r["year"]): r for r in [*panel, *baseline]}
    countries = sorted({r["iso3"] for r in panel})
    annual, country_comparison = [], []
    for code in countries:
        preferred = NSF_LATEST if 2024 in sources[code, NSF_LATEST] else NSF_WHOLE
        specifications = {
            preferred: "science_publications", NSF_WHOLE: "science_publications",
            NSF_FRACTIONAL: "fractional_science_publications", "CSET_AI": "ai_articles_publications",
        }
        for name, metric in specifications.items():
            series = sources[code, name]
            years = [year for year in STUDY if year in series]
            if years != list(range(min(years), max(years) + 1)):
                raise ValueError(f"External series is not continuous for {code} {name}.")
            first, last = min(years), max(years)
            intervals = last - first
            base = key[code, first]
            final = key[code, last]
            details = []
            for year in years:
                row = key[code, year]
                prior = key[code, year - 1]
                external = series[year]
                external_prior = series.get(year - 1)
                national, national_prior = row[metric], prior[metric]
                external_g = growth(external, external_prior)
                national_g = growth(national, national_prior)
                external_intensity = ratio(external, row["population"], 1e6)
                national_intensity = ratio(national, row["population"], 1e6)
                external_intensity_g = growth(external_intensity, ratio(external_prior, prior["population"], 1e6))
                national_intensity_g = growth(national_intensity, ratio(national_prior, prior["population"], 1e6))
                gdp_pc_growth = row[ECONOMY["real_gdp_per_capita_ppp"]]
                details.append({
                    "iso3": code, "country": row["country"], "year": year, "benchmark": name,
                    "preferred_whole_benchmark": name == preferred,
                    "openalex_definition": metric, "openalex_publications": national,
                    "external_publications": external, "openalex_minus_external_publications": national - external,
                    "openalex_minus_external_level_pct": growth(national, external),
                    "openalex_index_at_first_year_100": ratio(national, base[metric], 100),
                    "external_index_at_first_year_100": ratio(external, series[first], 100),
                    "openalex_annual_growth_pct": national_g, "external_annual_growth_pct": external_g,
                    "annual_growth_difference_pp": difference(national_g, external_g),
                    "openalex_intensity": national_intensity, "external_intensity": external_intensity,
                    "openalex_intensity_growth_pct": national_intensity_g, "external_intensity_growth_pct": external_intensity_g,
                    "real_gdp_pc_growth_pct": gdp_pc_growth,
                    "openalex_divergence_category": growth_category(gdp_pc_growth, national_intensity_g, .5),
                    "external_divergence_category": growth_category(gdp_pc_growth, external_intensity_g, .5),
                })
            annual.extend(details)
            comparable = [r for r in details if r["annual_growth_difference_pp"] is not None]
            a, b = base[metric], final[metric]
            x, y = series[first], series[last]
            oa_growth, ext_growth = growth(b, a), growth(y, x)
            world = sources.get(("WLD", name), {})
            oa_start_share = ratio(a, base.get(f"world_{metric}"), 100)
            oa_end_share = ratio(b, final.get(f"world_{metric}"), 100)
            ext_start_share = ratio(x, world.get(first), 100)
            ext_end_share = ratio(y, world.get(last), 100)
            country_comparison.append({
                "iso3": code, "country": final["country"], "benchmark": name, "year_start": first, "year_end": last,
                "preferred_whole_benchmark": name == preferred, "openalex_definition": metric,
                "openalex_start": a, "openalex_end": b, "external_start": x, "external_end": y,
                "openalex_change_count": b - a, "external_change_count": y - x,
                "difference_in_count_changes": (b - a) - (y - x), "openalex_minus_external_end_count": b - y,
                "openalex_minus_external_end_pct": growth(b, y),
                "openalex_growth_pct": oa_growth, "external_growth_pct": ext_growth,
                "growth_difference_pp": difference(oa_growth, ext_growth),
                "openalex_global_share_change_pp": oa_end_share - oa_start_share,
                "external_global_share_change_pp": ext_end_share - ext_start_share
                if ext_end_share is not None and ext_start_share is not None else None,
                "endpoint_direction_agrees": (b > a) == (y > x) and (b < a) == (y < x),
                "openalex_intensity_cagr_pct": compound_growth(ratio(a, base["population"]), ratio(b, final["population"]), intervals),
                "external_intensity_cagr_pct": compound_growth(ratio(x, base["population"]), ratio(y, final["population"]), intervals),
                "gdp_pc_cagr_pct": compound_growth(base["real_gdp_per_capita_ppp"], final["real_gdp_per_capita_ppp"], intervals),
                "comparable_annual_growth_rates": len(comparable),
                "annual_direction_agreements": sum(
                    (r["openalex_annual_growth_pct"] > 0) == (r["external_annual_growth_pct"] > 0)
                    and (r["openalex_annual_growth_pct"] < 0) == (r["external_annual_growth_pct"] < 0)
                    for r in comparable),
                "mean_abs_annual_growth_gap_pp": mean(abs(r["annual_growth_difference_pp"]) for r in comparable)
                if comparable else None,
                "annual_growth_rank_rho": rank_correlation([r["openalex_annual_growth_pct"] for r in comparable],
                                                           [r["external_annual_growth_pct"] for r in comparable]),
                "openalex_opposite_directions_matched_years": sum(r["openalex_divergence_category"] in OPPOSITE for r in comparable),
                "external_opposite_directions": sum(r["external_divergence_category"] in OPPOSITE for r in comparable),
                "exact_divergence_category_agreements": sum(
                    r["openalex_divergence_category"] == r["external_divergence_category"] for r in comparable),
            })
    return country_comparison, annual


def summarize_benchmarks(panel, comparisons):
    region = {row["iso3"]: row["region"] for row in panel}
    samples = {
        "preferred_whole": [row for row in comparisons if row["preferred_whole_benchmark"]],
        "common_2015_2023_whole": [row for row in comparisons if row["benchmark"] == NSF_WHOLE],
        "common_2015_2023_fractional": [row for row in comparisons if row["benchmark"] == NSF_FRACTIONAL],
        "cset_ai_articles": [row for row in comparisons if row["benchmark"] == "CSET_AI"],
    }
    output = []
    for name, rows in samples.items():
        for area in ("all", *sorted(set(region.values()))):
            group = [row for row in rows if area == "all" or region[row["iso3"]] == area]
            oa = [row["openalex_intensity_cagr_pct"] for row in group if row["openalex_intensity_cagr_pct"] is not None]
            ext = [row["external_intensity_cagr_pct"] for row in group if row["external_intensity_cagr_pct"] is not None]
            output.append({
                "benchmark_sample": name, "region": area, "countries": len(group),
                "countries_with_growth_agreement": sum(row["endpoint_direction_agrees"] for row in group),
                "comparable_annual_growth_rates": sum(row["comparable_annual_growth_rates"] for row in group),
                "annual_direction_agreements": sum(row["annual_direction_agreements"] for row in group),
                "openalex_intensity_cagr_observations": len(oa), "external_intensity_cagr_observations": len(ext),
                "openalex_intensity_cagr_median_pct": median(oa) if oa else None,
                "external_intensity_cagr_median_pct": median(ext) if ext else None,
                "openalex_intensity_cagr_positive": sum(value > 0 for value in oa),
                "external_intensity_cagr_positive": sum(value > 0 for value in ext),
            })
    return output


def divergence_sensitivity(panel, baseline, extension):
    index = {(r["iso2"], r["year"]): r for r in [*baseline, *panel, *extension]}
    def classify(row, measure, economy, threshold):
        prior = index[row["iso2"], row["year"] - 1]
        dg = growth(observation(row, measure), observation(prior, measure))
        eg = row[ECONOMY[economy]]
        return growth_category(eg, dg, threshold), None if dg is None or eg is None else dg - eg

    def evaluate(window, sample, measure, economy, threshold):
        tally, reference = Counter(), Counter()
        gaps = []
        mismatches = 0
        for row in sample:
            actual, gap = classify(row, measure, economy, threshold)
            tally[actual] += 1
            if actual == "missing":
                continue
            if gap is None:
                raise ValueError("Observed growth category without continuous growth gap.")
            gaps.append(gap)
            benchmark, _ = classify(row, "whole_intensity", "real_gdp_per_capita_ppp", .5)
            reference[benchmark] += 1
            mismatches += (actual in OPPOSITE) != (benchmark in OPPOSITE)
        examined = len(sample) - tally["missing"]
        opposite = sum(tally[key] for key in OPPOSITE)
        matched_reference = sum(reference[key] for key in OPPOSITE)
        return {
            "sample": window, "publication_outcome": measure, "economic_indicator": economy, "threshold_pp": threshold,
            "candidate_country_years": len(sample), "available_country_years": examined, "missing_country_years": tally["missing"],
            **{category: tally[category] for category in (
                "economy_grows_research_grows", "economy_contracts_research_grows",
                "economy_grows_research_contracts", "economy_contracts_research_contracts", "neutral_on_at_least_one_axis",
            )},
            "divergent_country_years": opposite, "divergent_pct": ratio(opposite, examined, 100),
            "matched_primary_divergent_count": matched_reference,
            "changed_divergence_status_vs_matched_primary": mismatches,
            "median_research_minus_economy_growth_pp": median(gaps) if gaps else None,
        }

    outputs = [evaluate("primary", panel, measure, economy, threshold)
               for measure, economy, threshold in product(MEASURES, ECONOMY, (0, .5, 1))]
    matched = {row["iso2"] for row in extension if row.get("science_publications") and row.get("population")
               and row.get(ECONOMY["real_gdp_per_capita_ppp"]) is not None}
    windows = {
        "omit_Indonesia": [r for r in panel if r["iso2"] != "ID"],
        "omit_Nigeria": [r for r in panel if r["iso2"] != "NG"],
        "omit_2020_2021": [r for r in panel if r["year"] not in (2020, 2021)],
        "matched_2025_countries_2015_2024": [r for r in panel if r["iso2"] in matched],
        "matched_2025_countries_2015_2025": [r for r in [*panel, *extension] if r["iso2"] in matched],
    }
    outputs.extend(evaluate(window, sample, "whole_intensity", "real_gdp_per_capita_ppp", .5)
                   for window, sample in windows.items())
    return outputs


def income_validation(panel, endpoints):
    end = {r["iso2"]: r for r in endpoints}
    events = read_csv(PHASE8 / "income_transitions.csv")
    outputs = []
    for alignment, post_boundary in product(("july", "january"), (False, True)):
        selected = [e for e in events if e["alignment"] == alignment
                    and (not post_boundary or e["study_boundary"] == "False")]
        counts = defaultdict(set)
        for event in selected:
            counts[event["iso2"]].add(event["direction"])
        stable = end.keys() - counts.keys()
        outputs.append({
            "alignment": alignment, "boundary_2015_excluded": post_boundary,
            "transition_countries": len(counts), "stable_countries": len(stable),
            "events": len(selected), "upward_events": sum(e["direction"] == "up" for e in selected),
            "downward_events": sum(e["direction"] == "down" for e in selected),
            "reversal_countries": sum(directions == {"up", "down"} for directions in counts.values()),
            "transition_country_codes": "|".join(sorted(counts)),
            "transition_median_intensity_cagr": median(end[c]["research_intensity_cagr_pct"] for c in counts),
            "stable_median_intensity_cagr": median(end[c]["research_intensity_cagr_pct"] for c in stable),
        })
    start = {r["iso2"]: r for r in panel if r["year"] == STUDY.start}
    grouping = defaultdict(list)
    for label in ("fy2015_income_group", "fy2016_income_group"):
        for code, row in start.items():
            grouping[label, row["region"], row[label]].append(end[code])
    return outputs, [{
        "baseline_income_definition": label, "region": region, "income_class": income, "countries": len(rows),
        "median_intensity_cagr_pct": median(r["research_intensity_cagr_pct"] for r in rows),
        "median_gdp_pc_cagr_pct": median(r["real_gdp_per_capita_ppp_cagr_pct"] for r in rows),
    } for (label, region, income), rows in sorted(grouping.items())]
