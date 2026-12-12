"""Descriptive answers for the expanded publication and economic study."""

from collections import Counter, defaultdict
from itertools import product
from statistics import mean, median

from scipy.stats import spearmanr

from build_phase6_baseline import STUDY
from build_phase8_panel import growth, ratio


def compound_growth(first, last, intervals):
    change = ratio(last, first)
    return None if change is None else 100 * (change ** (1 / intervals) - 1)


def endpoints(panel):
    keys = ("iso2", "iso3", "country", "region", "fy2016_income_group")
    trend_columns = ("science_publications", "research_intensity", "science_global_share_pct",
                     "real_gdp_per_capita_ppp", "ai_publications", "ai_national_share_pct",
                     "ai_relative_specialization")
    by_country = defaultdict(list)
    for row in panel:
        by_country[row["iso2"]].append(row)
    result = []
    for series in by_country.values():
        first, last = series[0], series[-1]
        intervals = last["year"] - first["year"]
        summary = {key: first[key] for key in keys}
        summary["intervals"] = intervals
        for column in trend_columns:
            summary[f"{column}_2015"] = first[column]
            summary[f"{column}_2024"] = last[column]
        for column in ("science_publications", "research_intensity", "real_gdp_per_capita_ppp", "ai_publications"):
            summary[f"{column}_cagr_pct"] = compound_growth(first[column], last[column], intervals)
        for column in ("science_global_share_pct", "ai_national_share_pct", "ai_relative_specialization"):
            summary[f"{column}_change"] = last[column] - first[column]
        result.append(summary)
    return result


def world_trend(panel, baseline):
    series = {}
    for row in [*baseline, *panel]:
        current = {
            "year": row["year"], "science_publications": row["world_science_publications"],
            "ai_publications": row["world_ai_publications"], "ai_share_pct": row["ai_world_share_pct"],
        }
        previous = series.setdefault(row["year"], current)
        if current != previous:
            raise ValueError("Repeated worldwide counts disagree.")
    first = series[STUDY.start]
    for year in STUDY:
        record = series[year]
        record["science_growth_since_2015_pct"] = growth(record["science_publications"], first["science_publications"])
        record["science_annual_growth_pct"] = growth(
            record["science_publications"], series.get(year - 1, {}).get("science_publications")
        )
    return [series[year] for year in STUDY]


def regional_income(end):
    groups = defaultdict(list)
    for row in end:
        for region, income in product((row["region"], "All"), (row["fy2016_income_group"], "All")):
            groups[region, income].append(row)
    return [{
        "region": region, "fy2016_income_group": income, "countries": len(rows),
        "median_output_cagr_pct": median(r["science_publications_cagr_pct"] for r in rows),
        "median_research_intensity_cagr_pct": median(r["research_intensity_cagr_pct"] for r in rows),
        "median_real_gdp_pc_cagr_pct": median(r["real_gdp_per_capita_ppp_cagr_pct"] for r in rows),
        "median_global_share_gain_pp": median(r["science_global_share_pct_change"] for r in rows),
    } for (region, income), rows in sorted(groups.items())]


def growth_category(gdp, intensity, threshold):
    if gdp is None or intensity is None:
        return "missing"
    if abs(gdp) <= threshold or abs(intensity) <= threshold:
        return "neutral_on_at_least_one_axis"
    economy = "grows" if gdp > 0 else "contracts"
    research = "grows" if intensity > 0 else "contracts"
    return f"economy_{economy}_research_{research}"


def divergence(panel):
    annual = []
    groups = defaultdict(list)
    for row in panel:
        gdp = row["real_gdp_per_capita_ppp_growth_pct"]
        research = row["research_intensity_growth_pct"]
        detail = {key: row[key] for key in ("iso2", "country", "region", "year", "fy2016_income_group")}
        detail.update({
            "real_gdp_pc_growth_pct": gdp, "research_intensity_growth_pct": research,
            "research_minus_economy_growth_pp": row["research_economic_growth_gap_pp"],
            "published_wdi_gdp_pc_growth_pct": row["real_gdp_per_capita_growth"],
            "published_minus_derived_gdp_pc_growth_pp": row["real_gdp_per_capita_growth"] - gdp
            if gdp is not None and row["real_gdp_per_capita_growth"] is not None else None,
        })
        for label, threshold in (("main_0_5_pp", .5), ("exact_zero", 0), ("one_pp", 1)):
            category = growth_category(gdp, research, threshold)
            detail[label] = category
            for region in ("All", row["region"]):
                groups[region, threshold].append((category, detail["research_minus_economy_growth_pp"]))
        annual.append(detail)
    categories = (
        "economy_grows_research_grows", "economy_contracts_research_grows",
        "economy_grows_research_contracts", "economy_contracts_research_contracts",
        "neutral_on_at_least_one_axis", "missing",
    )
    counts = []
    for (region, threshold), rows in sorted(groups.items()):
        tally = Counter(category for category, _ in rows)
        gaps = [gap for _, gap in rows if gap is not None]
        for category in categories:
            counts.append({
                "region": region, "neutral_threshold_pp": threshold, "category": category,
                "country_years": tally[category], "all_country_years": len(rows),
                "share_pct": 100 * tally[category] / len(rows),
                "median_gap_pp_all_categories": median(gaps) if gaps else None,
            })
    return annual, counts


def transition_analysis(panel, baseline, end, events, trajectories):
    annual_index = {(r["iso2"], r["year"]): r for r in [*baseline, *panel]}
    summary_index = {r["iso2"]: r for r in end}
    study_start = STUDY.start
    full_stable = {r["iso2"] for r in trajectories if r["classification_window"] == "july"
                   and not int(r["transition_events"])}
    calendar = defaultdict(list)
    for r in events:
        if r["alignment"] == "july":
            calendar[r["iso2"]].append(int(r["year"]))
    windows = []
    for event in events:
        if event["alignment"] != "july":
            continue
        scope, year = event["iso2"], int(event["year"])
        other_years = [other for other in calendar[scope] if other != year]
        anchor = annual_index[scope, year - 1]["research_intensity"]
        for offset in range(-2, 3):
            target = year + offset
            row = annual_index.get((scope, target), {})
            intensity = row.get("research_intensity")
            control = [
                ratio(annual_index[code, target]["research_intensity"],
                      annual_index[code, year - 1]["research_intensity"], 100)
                for code in sorted(full_stable) if (code, target) in annual_index
            ]
            windows.append({
                "iso2": scope, "country": event["country"], "event_year": year,
                "direction": event["direction"], "relative_year": offset, "calendar_year": target,
                "available": bool(row), "boundary_event": year == study_start,
                "event_window_overlaps": any(abs(year - other) <= 4 for other in other_years),
                "calendar_year_overlaps_other_window": any(abs(target - other) <= 2 for other in other_years),
                "nearest_other_event_years": min((abs(year - other) for other in other_years), default=None),
                "science_publications": row.get("science_publications"), "population": row.get("population"),
                "research_intensity": intensity, "real_gdp_per_capita_ppp": row.get("real_gdp_per_capita_ppp"),
                "research_intensity_index_prior_year_100": ratio(intensity, anchor, 100),
                "stable_country_median_index": median(control) if control else None,
                "stable_countries_with_data": len(control),
            })

    comparison, annual = [], []
    for scope in ("july", "july_post_baseline"):
        selected = [r for r in trajectories if r["classification_window"] == scope]
        for label, transition in (("stable", False), ("transitioned", True)):
            members = [r for r in selected if bool(int(r["transition_events"])) == transition]
            comparisons = [summary_index[r["iso2"]] for r in members]
            codes = sorted(r["iso2"] for r in members)
            comparison.append({
                "transition_window": scope, "group": label, "comparison_start_year": study_start,
                "comparison_end_year": STUDY.stop - 1, "countries": len(members), "iso2_codes": "|".join(codes),
                "events": sum(int(r["transition_events"]) for r in members),
                "reversal_countries": sum(r["trajectory"] == "reversal" for r in members),
                "median_intensity_cagr_pct": median(r["research_intensity_cagr_pct"] for r in comparisons),
                "median_gdp_pc_cagr_pct": median(r["real_gdp_per_capita_ppp_cagr_pct"] for r in comparisons),
            })
            for year in STUDY:
                intensities = [ratio(annual_index[code, year]["research_intensity"],
                                     annual_index[code, study_start]["research_intensity"], 100) for code in codes]
                annual.append({
                    "transition_window": scope, "group": label, "year": year, "countries": len(codes),
                    "median_intensity_index_2015_100": median(intensities),
                })
    return windows, comparison, annual


def disciplinary_analysis(panel, fields, end):
    countries = {row["iso2"]: row for row in end}
    index = {(r["iso2"], r["year"]): r for r in panel}
    periods = (("2015-2017", 2015, 2017), ("2022-2024", 2022, 2024))
    grouped_fields = defaultdict(dict)
    for row in fields:
        grouped_fields[row["iso2"], row["field_id"]][row["year"]] = row
    results, regional = [], defaultdict(list)
    for (code, field), series in grouped_fields.items():
        for period, start, finish in periods:
            records = [series[year] for year in range(start, finish + 1)]
            national = sum(r["field_publications"] for r in records)
            world = sum(r["world_field_publications"] for r in records)
            total_national = sum(index[code, year]["science_publications"] for year in range(start, finish + 1))
            total_world = sum(index[code, year]["world_science_publications"] for year in range(start, finish + 1))
            national_share = ratio(national, total_national, 100)
            world_share = ratio(world, total_world, 100)
            result = {
                "iso2": code, "field_id": field, "field_name": records[0]["field_name"], "period": period,
                "field_publications": national, "science_publications": total_national,
                "world_field_publications": world, "world_science_publications": total_world,
                "national_share_pct": national_share, "world_share_pct": world_share,
                "relative_specialization": ratio(national_share, world_share) if field != "unknown" else None,
            }
            results.append(result)
            for region in ("All", countries[code]["region"]):
                regional[region, field, period].append(result)

    regions = []
    for (region, field, period), records in sorted(regional.items()):
        regions.append({
            "region": region, "field_id": field, "field_name": records[0]["field_name"], "period": period,
            "countries": len(records), "mean_national_share_pct": mean(r["national_share_pct"] for r in records),
            "world_share_pct": records[0]["world_share_pct"],
        })

    ai = []
    for code, summary in countries.items():
        for period, start, finish in periods:
            records = [index[code, year] for year in range(start, finish + 1)]
            totals = {metric: sum(r[metric] for r in records) for metric in (
                "ai_publications", "science_publications", "world_ai_publications", "world_science_publications",
            )}
            share = ratio(totals["ai_publications"], totals["science_publications"], 100)
            world_share = ratio(totals["world_ai_publications"], totals["world_science_publications"], 100)
            ai.append({
                "iso2": code, "country": summary["country"], "region": summary["region"], "period": period,
                **totals, "ai_share_pct": share, "world_ai_share_pct": world_share,
                "ai_relative_specialization": ratio(share, world_share),
            })
    correlation = [
        {"pair": "2015-2024 real GDP per capita CAGR and AI specialization change", "measure": name,
         "countries": len(end), "spearman_rho": float(spearmanr(
            [r["real_gdp_per_capita_ppp_cagr_pct"] for r in end], [r[name] for r in end]
         ).statistic)}
        for name in ("ai_national_share_pct_change", "ai_relative_specialization_change")
    ]
    pooled_shares = {(r["iso2"], r["field_id"], r["period"]): r["national_share_pct"] for r in results}
    field_names = {r["field_id"]: r["field_name"] for r in fields if r["field_id"] != "unknown"}
    field_correlations = []
    for field, field_name in sorted(field_names.items()):
        deltas = [
            pooled_shares[code, field, "2022-2024"] - pooled_shares[code, field, "2015-2017"]
            for code in countries
        ]
        coefficient = spearmanr([r["real_gdp_per_capita_ppp_cagr_pct"] for r in end], deltas).statistic
        field_correlations.append({
            "field_id": field, "field_name": field_name, "countries": len(countries),
            "median_pooled_share_change_pp": median(deltas), "spearman_rho": float(coefficient),
        })
    return results, regions, ai, correlation, field_correlations
