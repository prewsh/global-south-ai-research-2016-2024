"""Check the handover using frozen inputs and an independent numerical calculation."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from math import fsum, isclose, log
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def json_file(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def sha(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def near(observed, expected, label):
    require(isclose(float(observed), float(expected), rel_tol=1e-9, abs_tol=1e-9),
            f"{label}: expected {expected}, observed {observed}")


def manifest_files():
    phase8 = json_file("data/phase8/quality_manifest.json")
    phase9 = json_file("data/phase9/analysis_manifest.json")
    phase10 = json_file("data/phase10/validation_manifest.json")
    archive = json_file("research_history/snapshot_manifest.json")
    checks = dict(json_file("data/phase8/source_checksums.json")["sha256"])
    checks.update({f"data/phase8/{name}": item["sha256"] for name, item in phase8["outputs"].items()})
    checks.update({name: item["sha256"] for name, item in phase9["tables"].items()})
    checks.update({f"data/phase10/{name}": item["sha256"] for name, item in phase10["outputs"].items()})
    checks.update(phase10["input_sha256"])
    checks.update({f"research_history/original-ai-study/{name}": checksum
                   for name, checksum in archive["files_sha256"].items()})
    for name, expected in checks.items():
        require(sha(name) == expected, f"Frozen checksum mismatch: {name}")
    return len(checks)


def growth(value, prior):
    return 100 * (value / prior - 1)


def cagr(value, prior, intervals):
    return 100 * ((value / prior) ** (1 / intervals) - 1)


def research_intensity(row):
    return 1e6 * float(row["science_publications"]) / float(row["population"])


def growth_sign(value):
    return 1 if value > .5 else -1 if value < -.5 else 0


def review_descriptives(panel, base):
    keys = {(r["iso2"], int(r["year"])): r for r in [*base, *panel]}
    codes = {r["iso2"] for r in panel}
    require(len(codes) == 18 and len(panel) == 180, "Unexpected scope")
    require(len(keys) == 234 and all((code, year) in keys for code in codes for year in range(2012, 2025)),
            "Panel contains duplicate or missing country-years")
    require(set(Counter((r["region"], r["fy2016_income_group"])
                        for r in keys.values() if r["year"] == "2015").values()) == {3},
            "Baseline income strata are unbalanced")

    counts = Counter()
    for row in panel:
        year = int(row["year"])
        prior = keys[row["iso2"], year - 1]
        intensity = research_intensity(row)
        near(row["research_intensity"], intensity, "Papers per million")
        near(row["science_global_share_pct"], 100 * float(row["science_publications"]) /
             float(row["world_science_publications"]), "National share of world science")
        near(row["fractional_ai_relative_specialization"],
             (float(row["fractional_ai_publications"]) / float(row["fractional_science_publications"])) /
             (float(row["world_fractional_ai_publications"]) / float(row["world_fractional_science_publications"])),
             "Fractional AI relative specialization")
        econ = growth(float(row["real_gdp_per_capita_ppp"]), float(prior["real_gdp_per_capita_ppp"]))
        counts[growth_sign(econ), growth_sign(growth(intensity, research_intensity(prior)))] += 1
    category_counts = [counts[1, 1], counts[-1, 1], counts[1, -1], counts[-1, -1]]
    require(category_counts == [111, 28, 17, 4] and sum(category_counts) == 160, "Primary categories changed")

    endpoints = {r["iso2"]: r for r in read("data/phase9/country_endpoints.csv")}
    intensity_cagrs = defaultdict(list)
    for code in sorted(codes):
        first, last = keys[code, 2015], keys[code, 2024]
        fields = ("science_publications", "research_intensity", "real_gdp_per_capita_ppp")
        for field in fields:
            value = cagr(float(last[field]), float(first[field]), 9)
            near(endpoints[code][f"{field}_cagr_pct"], value, f"{code} {field} CAGR")
        intensity_cagrs[first["region"]].append(float(endpoints[code]["research_intensity_cagr_pct"]))
    require(all(v > 0 for values in intensity_cagrs.values() for v in values), "Intensity increase did not persist")
    for area, expected in (("Asia", 14.73), ("Africa", 8.54), ("Latin America", 4.82)):
        near(round(median(intensity_cagrs[area]), 2), expected, area)
    near(round(median(float(r["science_publications_cagr_pct"]) for r in endpoints.values()), 2), 12.00, "Paper median")
    near(round(median(float(r["research_intensity_cagr_pct"]) for r in endpoints.values()), 2), 10.15, "Intensity median")
    return keys


def review_external(keys):
    nsf = {(r["source"], r["scope"], int(r["year"])): float(r["publications"])
           for r in read("data/phase7/external_publication_benchmarks.csv") if r["publications"]}
    iso2 = {r["iso3"]: r["iso2"] for r in keys.values()}
    preferred = [r for r in read("data/phase10/external_country_validation.csv") if r["preferred_whole_benchmark"] == "True"]
    require(len(preferred) == 18, "External comparisons must cover every selected country")
    results, world_share_declines = Counter(), []
    for row in preferred:
        country, b = row["iso3"], row["benchmark"]
        y = 2024 if ("NSF_2026_S17", country, 2024) in nsf else 2023
        require(int(row["year_start"]) == 2015 and int(row["year_end"]) == y, "Wrong matched window")
        start, end = nsf[b, country, 2015], nsf[b, country, y]
        near(row["external_growth_pct"], growth(end, start), f"{country} Scopus growth")
        pa, pb = (float(keys[iso2[country], k]["population"]) for k in (2015, y))
        rate = cagr(end / pb, start / pa, y - 2015)
        near(row["external_intensity_cagr_pct"], rate, f"{country} Scopus intensity CAGR")
        results["matched_publication_and_intensity_gains"] += end > start and rate > 0
        delta = end / nsf[b, "WLD", y] - start / nsf[b, "WLD", 2015]
        near(row["external_global_share_change_pp"], 100 * delta, f"{country} Scopus world share")
        if delta <= 0:
            world_share_declines.append(country)
        results[str(y)] += 1
    require(results == {"2024": 11, "2023": 7, "matched_publication_and_intensity_gains": 18}, "Unexpected benchmark coverage")
    require(set(world_share_declines) == {"BRA", "MEX"}, "External world share findings changed")


def review_income_fields_ai(panel, keys):
    events = [r for r in panel if r["july_transition"] == "True"]
    later = [r for r in events if r["year"] != "2015"]
    require((len(events), len(later), len({r["iso2"] for r in events}), len({r["iso2"] for r in later}))
            == (8, 6, 5, 3), "Income event counts changed")
    require(Counter(r["july_transition_direction"] for r in events) == {"up": 6, "down": 2}, "Income directions changed")

    fields = defaultdict(Counter)
    for row in read("data/phase8/field_panel_2015_2024.csv"):
        year = int(row["year"])
        window = "early" if year < 2018 else "late" if year > 2021 else None
        if window:
            fields[row["field_id"], row["iso2"]][window] += int(row["field_publications"])
    denominators = defaultdict(Counter)
    for (field, code), values in fields.items():
        denominators[code].update(values)
    shifts = defaultdict(list)
    for (field, code), values in fields.items():
        shifts[field].append(100 * (values["late"] / denominators[code]["late"] -
                                    values["early"] / denominators[code]["early"]))
    checks = {r["field_id"]: r for r in read("data/phase10/field_share_sensitivity.csv") if r["sample"] == "all_18"}
    for field, values in shifts.items():
        near(checks[field]["shift_pp"], mean(values), f"Field {field} pooled shift")
    require(max(shifts, key=lambda key: mean(shifts[key])) == "33" and
            min(shifts, key=lambda key: mean(shifts[key])) == "11", "Leading field shifts changed")

    codes = {r["iso2"] for r in panel}
    domestic = sum(float(keys[c, 2024]["ai_national_share_pct"]) > float(keys[c, 2015]["ai_national_share_pct"])
                   for c in codes)
    relative = sum(float(keys[c, 2024]["ai_relative_specialization"]) > float(keys[c, 2015]["ai_relative_specialization"])
                   for c in codes)
    require((domestic, relative) == (16, 5), "Primary AI specialization counts changed")


def review_model_slopes(panel, keys):
    """Use direct demeaning and dot products, with no imports from either analysis implementation."""
    stored = {r["model"]: r for r in read("data/phase10/statistical_sensitivity.csv")}

    def series(code, year, diff, measure):
        field = "real_gdp_per_capita_ppp"
        now = keys[code, year]
        value = log(research_intensity(now) if measure == "science" else float(now[field]))
        if diff:
            last = keys[code, year - 1]
            value -= log(research_intensity(last) if measure == "science" else float(last[field]))
        return value

    def demean(values, diff):
        by_country, by_year = defaultdict(list), defaultdict(list)
        for (code, year), value in values.items():
            by_country[code].append(value)
            by_year[year].append(value)
        overall = mean(values.values())
        return {
            (code, year): value - mean(by_year[year]) - (mean(by_country[code]) - overall if not diff else 0)
            for (code, year), value in values.items()
        }

    units = [(r["iso2"], int(r["year"])) for r in panel]
    for diff, label in ((False, "levels"), (True, "changes")):
        y = demean({(c, t): series(c, t, diff, "science") for c, t in units}, diff)
        for lag in range(3):
            x = demean({(c, t): series(c, t - lag, diff, "gdp") for c, t in units}, diff)
            estimate = fsum(x[key] * y[key] for key in units) / fsum(x[key] ** 2 for key in units)
            name = f"gdp_{label}_lag{lag}_full"
            near(stored[name]["estimate"], estimate, name)


def review():
    panel = read("data/phase8/panel_2015_2024.csv")
    keys = review_descriptives(panel, read("data/phase8/baseline_2012_2014.csv"))
    review_external(keys)
    review_income_fields_ai(panel, keys)
    review_model_slopes(panel, keys)
    return [
        "Panel shape, income strata and 180 publication intensity and denominator calculations",
        "Annual divergence categories, country CAGRs and regional growth medians",
        "18 matched benchmark endpoints and national world-share comparisons",
        "Income transition boundaries, 27 pooled field shifts and primary AI specialization counts",
        "Six primary GDP model point estimates via direct demeaning and dot products",
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-only", action="store_true")
    args = parser.parse_args()
    files = manifest_files()
    print(f"Verified {files} frozen file checksums, including the original study snapshot.")
    if args.data_only:
        return
    checks = review()
    for item in checks:
        print(f"PASS {item}")
    assets = sorted(
        p for pattern in ("outputs/figures/phase11/*", "outputs/tables/phase11/*")
        for p in ROOT.glob(pattern) if p.is_file()
    )
    require(len(assets) == 27, "Expected 6 figures in 3 formats and 9 table files")
    receipt = {
        "frozen_files_verified": files,
        "implementation_check": checks,
        "scope": "Secondary implementation of selected calculations; no external human peer review",
        "cash_spent_usd": 0,
        "data_api_requests": 0,
        "handover_asset_sha256": {str(p.relative_to(ROOT)): sha(p) for p in assets},
    }
    path = ROOT / "evidence/reproducibility.json"
    path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
