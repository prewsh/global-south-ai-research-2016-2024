"""Compare OpenAlex trends with the frozen CSET/ETO releases on common support."""

import csv
import hashlib
import io
import json
import zipfile
from collections import defaultdict

import duckdb
import pycountry
from scipy.stats import spearmanr

from analyze_phase3 import read_csv
from openalex import ROOT, collection_years, country_codes
from phase4_sensitivity import OUT, write_rows
from prepare_publications import OUTPUT as PARQUET

SOURCES = ROOT / "data/validation"
COUNTRY_ZIP = "cset_country_ai_activity.zip"
PAIR_ZIP = "cset_cross_border.zip"
NAMES = {"Iran": "IR", "Russia": "RU", "South Korea": "KR", "Taiwan": "TW", "Turkey": "TR", "Vietnam": "VN",
         "Brunei": "BN", "Venezuela": "VE"}


def alpha2(name):
    return NAMES[name] if name in NAMES else pycountry.countries.lookup(name).alpha_2


def release_rows(filename, member):
    path = SOURCES / filename
    recorded = json.loads((SOURCES / "source_manifest.json").read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != recorded[f"data/validation/{filename}"]["sha256"]:
        raise ValueError(f"CSET source checksum mismatch: {filename}")
    with zipfile.ZipFile(path) as archive, archive.open(member) as stream:
        return list(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")))


def rho(a, b):
    return float(spearmanr(a, b).statistic) if len(a) >= 3 and len(set(a)) > 1 and len(set(b)) > 1 else None


def count_trends(annual):
    names = {r["country_name"]: r["country"] for r in annual}
    cset_rows = release_rows(COUNTRY_ZIP, "cat/publications_yearly_articles.csv")
    counts = {}
    for row in cset_rows:
        if row["field"] == "All" and row["country"] in names and int(row["year"]) in collection_years():
            key = names[row["country"]], int(row["year"])
            if key in counts:
                raise ValueError(f"Duplicate CSET country-year {key}")
            counts[key] = row
    pairs = []
    for row in annual:
        key = row["country"], int(row["year"])
        cset = counts.get(key)
        complete = cset is not None and cset["complete"].lower() == "true"
        pairs.append({
            "country": key[0], "year": key[1], "openalex_primary_ai_publications": int(row["ai_works"]),
            "cset_all_ai_articles": int(cset["num_articles"]) if cset else None,
            "cset_materially_complete": complete, "included_in_comparison": complete,
        })
    summaries = []
    for country in sorted(country_codes()):
        rows = [r for r in pairs if r["country"] == country and r["included_in_comparison"]]
        cset = [r["cset_all_ai_articles"] for r in rows]
        openalex = [r["openalex_primary_ai_publications"] for r in rows]
        if len(rows) < 2:
            raise ValueError(f"Insufficient complete CSET–OpenAlex years for {country}")
        summaries.append({
            "country": country, "common_complete_years": len(rows), "first_year": rows[0]["year"], "last_year": rows[-1]["year"],
            "openalex_endpoint_change": openalex[-1] - openalex[0],
            "cset_endpoint_change": cset[-1] - cset[0],
            "endpoint_direction_agrees": (openalex[-1] > openalex[0]) == (cset[-1] > cset[0]) and
            (openalex[-1] < openalex[0]) == (cset[-1] < cset[0]),
            "annual_count_rank_correlation": rho(openalex, cset),
        })
    return pairs, summaries


def bilateral():
    focal = set(country_codes())
    cset_rows = release_rows(PAIR_ZIP, "country_research_collaborations/Artificial intelligence.csv")
    with duckdb.connect() as db:
        db.read_parquet(str(PARQUET / "primary/publication_country.parquet")).create_view("links")
        oa = {
            (country, partner, year): n for country, partner, year, n in db.execute("""
                SELECT country, partner, year, count(*) FROM links, unnest(foreign_partners) AS t(partner)
                WHERE ai_primary GROUP BY country, partner, year
            """).fetchall()
        }
    pairs = []
    seen = {}
    for row in cset_rows:
        year = int(row["year"])
        if year not in collection_years() or row["complete"].lower() != "true":
            continue
        a, b = alpha2(row["country1"]), alpha2(row["country2"])
        for country, partner in ((a, b), (b, a)):
            if country in focal:
                key = (country, partner, year)
                count = int(row["num_articles"])
                if key in seen:
                    if seen[key] != count:
                        raise ValueError(f"Conflicting mirrored CSET pair-year {key}")
                    continue
                seen[key] = count
                pairs.append({
                    "country": country, "partner": partner, "year": year,
                    "openalex_primary_ai_partner_links": oa.get(key, 0),
                    "cset_ai_joint_publications": count,
                })
    result, recent = [], []
    for country in sorted(focal):
        selected = [r for r in pairs if r["country"] == country]
        if not selected:
            raise ValueError(f"No complete reported CSET pairs for {country}")
        partners = defaultdict(lambda: [0, 0, 0])
        for r in selected:
            if r["year"] >= 2022:
                meter = partners[r["partner"]]
                meter[0] += r["openalex_primary_ai_partner_links"]
                meter[1] += r["cset_ai_joint_publications"]
                meter[2] += 1
        top_openalex = min(partners, key=lambda name: (-partners[name][0], name))
        top_cset = min(partners, key=lambda name: (-partners[name][1], name))
        result.append({
            "country": country, "common_reported_pair_years": len(selected),
            "openalex_zero_on_reported_cset_pairs": sum(r["openalex_primary_ai_partner_links"] == 0 for r in selected),
            "pair_year_rank_correlation": rho([r["openalex_primary_ai_partner_links"] for r in selected],
                                              [r["cset_ai_joint_publications"] for r in selected]),
            "recent_partners_on_common_support": len(partners),
            "recent_top_partner_openalex": top_openalex, "recent_top_partner_cset": top_cset,
            "recent_top_partner_agrees": top_openalex == top_cset,
        })
        recent.extend({
            "country": country, "partner": name, "openalex_primary_ai_partner_links": v[0],
            "cset_ai_joint_publications": v[1], "complete_reported_years_2022_2024": v[2],
        } for name, v in sorted(partners.items()))
    return sorted(pairs, key=lambda r: (r["country"], r["partner"], r["year"])), result, recent


def main():
    pairs, summary = count_trends(read_csv(ROOT / "outputs/tables/phase3/annual_metrics.csv"))
    bilateral_pairs, bilateral_summary, recent = bilateral()
    for name, rows in (
        ("cset_country_year_comparison", pairs), ("cset_national_trend_summary", summary),
        ("cset_bilateral_pair_year_comparison", bilateral_pairs), ("cset_bilateral_summary", bilateral_summary),
        ("cset_recent_bilateral_common_support", recent),
    ):
        write_rows(OUT / f"{name}.csv", rows)
    print(f"Compared {len(pairs)} national country-years and {len(bilateral_pairs)} reported CSET bilateral pair-years.")


if __name__ == "__main__":
    main()
