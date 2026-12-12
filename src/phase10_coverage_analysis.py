"""Summarize document types, fields, venue cohorts and AI measurement sensitivity."""

from collections import defaultdict
from statistics import mean

from build_phase6_baseline import STUDY
from build_phase8_panel import growth, ratio


def grouped_by_country(input_rows):
    groups = defaultdict(dict)
    for row in input_rows:
        groups[row["iso2"]][row["year"]] = row
    return groups


def coverage_summaries(panel, fields, coverage, venues):
    by_country = grouped_by_country(panel)
    coverage_by_country = grouped_by_country(coverage)
    venue_endpoints = defaultdict(dict)
    host_endpoints = defaultdict(lambda: defaultdict(int))
    for row in venues:
        if row["year"] not in (STUDY.start, STUDY.stop - 1):
            continue
        code = row["iso2"]
        venue_endpoints[code, row["source_id"]][row["year"]] = row
        if row["host_id"]:
            host_endpoints[code, row["host_id"], row["host_name"]][row["year"]] += row["publications"]

    field_keys = defaultdict(dict)
    for row in fields:
        if row["year"] in (STUDY.start, STUDY.stop - 1):
            field_keys[row["iso2"], row["field_id"], row["field_name"]][row["year"]] = row["field_publications"]

    field_changes, doc_types, country_changes, venue_leaders, host_leaders = [], [], [], [], []
    for code, records in sorted(by_country.items()):
        first_year, last_year = STUDY.start, STUDY.stop - 1
        first, last = records[first_year], records[last_year]
        coverage_rows = coverage_by_country[code]
        cov_start, cov_end = coverage_rows[first_year], coverage_rows[last_year]
        total_gain = last["science_publications"] - first["science_publications"]
        venue_gain = cov_end["live_science"] - cov_start["live_science"]
        for year, row in sorted(records.items()):
            doc_types.append({
                "iso2": code, "country": row["country"], "year": year,
                "science_publications": row["science_publications"], "article_publications": row["articles_publications"],
                "conference_paper_publications": row["science_publications"] - row["articles_publications"],
                "article_share_pct": ratio(row["articles_publications"], row["science_publications"], 100),
            })
        country_summary = {"iso2": code, "country": first["country"], "phase9_output_gain": total_gain,
                           "live_output_gain": venue_gain}
        for metric in (
            "live_science", "unknown_primary_source", "single_recorded_affiliation_country", "no_resolved_institution",
            "recorded_domestic_venue_publications", "tracked_venue_publications",
            "tracked_domestic_venue_publications", "tracked_nonlocal_venue_publications",
            "tracked_missing_venue_country_publications", "stable_tracked_venue_publications",
            "stable_tracked_journal_publications", "stable_2015_top_venue_publications",
            "top10_named_venue_publications", "top10_named_host_publications",
        ):
            a, b = cov_start[metric], cov_end[metric]
            country_summary |= {
                f"{metric}_2015": a, f"{metric}_2024": b, f"{metric}_growth_pct": growth(b, a),
                f"{metric}_share_2015_pct": ratio(a, cov_start["live_science"], 100),
                f"{metric}_share_2024_pct": ratio(b, cov_end["live_science"], 100),
                f"{metric}_share_of_live_gain_pct": ratio(b - a, venue_gain, 100),
            }
        country_summary["article_share_of_frozen_gain_pct"] = ratio(
            last["articles_publications"] - first["articles_publications"], total_gain, 100
        )
        country_summary["conference_paper_share_of_frozen_gain_pct"] = (
            100 - country_summary["article_share_of_frozen_gain_pct"]
        )
        country_changes.append(country_summary)

        for (scope, field, title), years in field_keys.items():
            if scope != code:
                continue
            a, b = years[first_year], years[last_year]
            field_changes.append({
                "iso2": code, "field_id": field, "field": title, "count_2015": a, "count_2024": b,
                "absolute_gain": b-a, "share_of_country_gain_pct": ratio(b-a, total_gain, 100),
                "national_share_shift_pp": ratio(b, last["science_publications"], 100)
                - ratio(a, first["science_publications"], 100),
            })
        national_sources = []
        for (scope, venue), years in venue_endpoints.items():
            if scope != code:
                continue
            last_record = years.get(last_year) or years[first_year]
            a = years.get(first_year, {}).get("publications", 0)
            b = years.get(last_year, {}).get("publications", 0)
            national_sources.append({
                "iso2": code, "source_id": venue, "source_name": last_record["source_name"],
                "source_country": last_record["source_country"], "source_type": last_record["source_type"],
                "source_index_created_date": last_record["source_index_created_date"],
                "publications_2015": a, "publications_2024": b, "absolute_gain": b-a,
            })
        venue_leaders.extend(sorted(national_sources, key=lambda r: (-r["absolute_gain"], r["source_id"]))[:15])
        national_hosts = []
        for (scope, hostid, host_label), years in host_endpoints.items():
            if scope != code:
                continue
            a, b = years.get(first_year, 0), years.get(last_year, 0)
            national_hosts.append({
                "iso2": code, "host_id": hostid, "host_name": host_label,
                "tracked_publications_2015": a, "tracked_publications_2024": b, "absolute_gain_in_cohort": b-a,
            })
        host_leaders.extend(sorted(national_hosts, key=lambda r: (-r["absolute_gain_in_cohort"], r["host_id"]))[:15])
    return country_changes, doc_types, field_changes, venue_leaders, host_leaders


def specialization_sensitivity(panel):
    columns = {
        "whole_primary": ("ai_national_share_pct", "ai_relative_specialization"),
        "whole_strict": ("strict_ai_national_share_pct", "strict_ai_relative_specialization"),
        "article_primary": ("ai_articles_national_share_pct", "ai_articles_relative_specialization"),
        "fractional_primary": ("fractional_ai_national_share_pct", "fractional_ai_relative_specialization"),
    }
    raw, summaries = [], []
    for code, rows in grouped_by_country(panel).items():
        start, end = rows[STUDY.start], rows[STUDY.stop - 1]
        for definition, (national, relative) in columns.items():
            raw.append({
                "iso2": code, "country": start["country"], "definition": definition,
                "national_share_2015_pct": start[national], "national_share_2024_pct": end[national],
                "national_change_pp": end[national] - start[national],
                "relative_specialization_2015": start[relative], "relative_specialization_2024": end[relative],
                "relative_change": end[relative] - start[relative],
            })
    for definition in columns:
        for omitted in (None, "ID"):
            sample = [r for r in raw if r["definition"] == definition and r["iso2"] != omitted]
            summaries.append({
                "definition": definition, "excluded_country": omitted, "countries": len(sample),
                "national_ai_share_increased": sum(r["national_change_pp"] > 0 for r in sample),
                "relative_ai_specialization_increased": sum(r["relative_change"] > 0 for r in sample),
                "above_world_benchmark_in_2024": sum(r["relative_specialization_2024"] > 1 for r in sample),
            })
    return raw, summaries


def field_shift_sensitivity(field_periods):
    base = defaultdict(lambda: defaultdict(list))
    for row in field_periods:
        for name, excluded in (("all_18", None), ("omit_Indonesia", "ID"), ("omit_Nigeria", "NG")):
            if row["iso2"] != excluded:
                base[name, row["field_id"], row["field_name"]][row["period"]].append(float(row["national_share_pct"]))
    outputs = []
    for (sample, code, title), obs in sorted(base.items()):
        a, b = (mean(obs[key]) for key in ("2015-2017", "2022-2024"))
        outputs.append({
            "sample": sample, "field_id": code, "field_name": title,
            "mean_share_2015_2017_pct": a, "mean_share_2022_2024_pct": b, "shift_pp": b-a,
        })
    return outputs
