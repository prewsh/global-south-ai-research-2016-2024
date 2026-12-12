"""Build the expanded analytical panel and its diagnostics from frozen inputs."""

import json
from collections import Counter
from itertools import product
from math import isfinite, log

from build_phase6_baseline import COUNTRIES, INCOME_RANK, STUDY, read_csv, sha256, write_csv
from collect_phase7_fields import DATA as PHASE7, FIELD_MANIFEST, YEARS
from openalex import CONFIG, ROOT, write_json

DATA = ROOT / "data/phase8"
CHECKSUMS = DATA / "source_checksums.json"
PROCESSED = ROOT / "data/processed"
EXTENSION_YEAR = CONFIG["sensitivity_year"]
INDICATORS = tuple(CONFIG["world_bank_indicators"])
WHOLE_COUNTS = (
    "science_publications", "ai_publications", "strict_ai_publications",
    "articles_publications", "ai_articles_publications",
)
FRACTIONAL_COUNTS = ("fractional_science_publications", "fractional_ai_publications")
COUNTS = WHOLE_COUNTS + FRACTIONAL_COUNTS
EXTENSION_COUNTS = dict(zip(WHOLE_COUNTS, (
    "total_publications", "primary_ai_publications", "strict_ai_publications",
    "total_articles", "primary_ai_articles",
)))
R_AND_D = ("rd_expenditure_pct_gdp", "researchers_per_million")
LOGS = ("research_intensity", "real_gdp_per_capita_ppp")
GROWTH_MEASURES = (
    "science_publications", "research_intensity", "real_gdp_per_capita_ppp", "real_gni_per_capita",
)
LAG_MEASURES = (
    "real_gdp_per_capita_ppp", "real_gni_per_capita", "gni_per_capita_atlas",
    "real_gdp_per_capita_growth", "real_gdp_growth", "real_gdp_per_capita_ppp_growth_pct",
    "log_real_gdp_per_capita_ppp", "delta_log_real_gdp_per_capita_ppp",
)


def verified_sources():
    pinned = json.loads(CHECKSUMS.read_text())
    for relative, digest in pinned["sha256"].items():
        if sha256(ROOT / relative) != digest:
            raise ValueError(f"Phase 8 source fingerprint mismatch: {relative}")
    manifest = json.loads((PHASE7 / "external_source_manifest.json").read_text())
    for name in ("income_source_history.csv", "world_bank_indicators.csv", "uis_research_inputs.csv"):
        if manifest["outputs"][name]["sha256"] != pinned["sha256"][f"data/phase7/{name}"]:
            raise ValueError(f"Phase 8 fingerprint disagrees with the Phase 7 manifest: {name}")
    return pinned


def index_rows(rows, columns, label, expected=None):
    result = {}
    for row in rows:
        key = tuple(int(row[column]) if column in ("year", "calendar_year") else row[column]
                    for column in columns)
        if key in result:
            raise ValueError(f"{label} has a duplicate key: {key}")
        result[key] = row
    if expected is not None and result.keys() != expected:
        raise ValueError(f"{label} has missing or unexpected keys.")
    return result


def number(value, value_type=float):
    if value is None or value == "":
        return None
    parsed = value_type(value)
    if not isfinite(parsed):
        raise ValueError(f"Non-finite source value: {value}")
    return parsed


def ratio(numerator, denominator, scale=1):
    if numerator is None or denominator is None or denominator <= 0:
        return None
    return scale * numerator / denominator


def growth(current, previous):
    value = ratio(current, previous)
    return 100 * (value - 1) if value is not None else None


def log_level(value):
    return log(value) if value is not None and value > 0 else None


def difference(left, right):
    return left - right if left is not None and right is not None else None


def income_direction(previous, current):
    movement = difference(INCOME_RANK.get(current), INCOME_RANK.get(previous))
    if movement is None:
        return None
    if movement > 0:
        return "up"
    if movement < 0:
        return "down"
    return "stable"


def period(year):
    if year == EXTENSION_YEAR:
        return "extension"
    return "primary" if year in STUDY else "baseline"


def published_counts(whole, fractional):
    return {**{metric: number(whole.get(metric), int) for metric in WHOLE_COUNTS},
            **{metric: number(fractional.get(metric)) for metric in FRACTIONAL_COUNTS}}


def input_tables(countries):
    iso2 = {row["iso2"] for row in countries}
    iso3 = {row["iso3"] for row in countries}
    if len(countries) != 18 or len(iso2) != 18 or len(iso3) != 18 or EXTENSION_YEAR != YEARS.stop:
        raise ValueError("Invalid Phase 8 sample or extension configuration.")
    scope_keys = set(product(iso2 | {"world"}, YEARS))
    country_keys = set(product(iso3, YEARS))
    whole = index_rows(read_csv(PHASE7 / "openalex_annual_counts.csv"), ("scope", "year"), "Whole", scope_keys)
    fractional = index_rows(read_csv(PHASE7 / "openalex_fractional_counts.csv"), ("scope", "year"),
                            "Fractional", scope_keys)
    wdi = index_rows(read_csv(PHASE7 / "world_bank_indicators.csv"), ("iso3", "year"), "WDI", country_keys)
    income = index_rows(read_csv(PHASE7 / "income_source_history.csv"), ("iso3", "year"), "Income", country_keys)
    uis = index_rows(read_csv(PHASE7 / "uis_research_inputs.csv"), ("iso3", "year", "metric"), "UIS")
    if (any(r["period"] != period(year) for table in (whole, fractional, wdi) for (_, year), r in table.items())
            or any((code, year) not in country_keys or metric not in R_AND_D for code, year, metric in uis)):
        raise ValueError("A source period, economic series or country key is inconsistent.")
    for (code, year, metric), row in uis.items():
        if row["world_bank_value"] != wdi[code, year][metric]:
            raise ValueError(f"UIS extract uses a different WDI observation: {code}, {year}, {metric}.")

    ext_counts = index_rows(read_csv(PROCESSED / "publication_counts_2025.csv"), ("scope", "year"), "Extension counts")
    ext_wdi = index_rows(read_csv(PROCESSED / "worldbank_indicators_2025.csv"), ("iso3", "year"), "Extension WDI")
    if any(year != EXTENSION_YEAR for table in (ext_counts, ext_wdi) for _, year in table):
        raise ValueError("Unexpected year in the archived extension.")
    return whole, fractional, wdi, income, uis, ext_counts, ext_wdi


def build_income(year, country, source, previous):
    if year == EXTENSION_YEAR:
        source = {
            "january_income_group": previous["july_income_group"],
            "january_fiscal_year": year, "fy2015_income_group": previous["fy2015_income_group"],
        }
    else:
        if (int(source["january_fiscal_year"]) != year or int(source["july_fiscal_year"]) != year + 1
                or source["july_effective_date"] != f"{year}-07-01"
                or int(source["july_gni_reference_year"]) != year - 1
                or source["fy2016_income_group"] != country["fy2016_income_group"]
                or source["fy2015_income_group"] not in INCOME_RANK
                or source["january_income_group"] not in INCOME_RANK
                or source["july_income_group"] not in INCOME_RANK):
            raise ValueError(f"Invalid fiscal-year alignment: {country['iso3']}, {year}.")
        if previous and (previous["july_income_group"] != source["january_income_group"]
                         or previous["fy2015_income_group"] != source["fy2015_income_group"]):
            raise ValueError(f"Income history is discontinuous: {country['iso3']}, {year}.")
    january = source["january_income_group"]
    july = source.get("july_income_group")
    previous_january = previous.get("january_income_group")
    january_direction = income_direction(previous_january, january)
    july_direction = income_direction(january, july)
    return {
        "fy2015_income_group": source["fy2015_income_group"],
        "january_fiscal_year": int(source["january_fiscal_year"]), "january_income_group": january,
        "january_gni_reference_year": year - 2, "january_classification_effective_date": f"{year - 1}-07-01",
        "july_fiscal_year": number(source.get("july_fiscal_year"), int), "july_income_group": july,
        "july_gni_reference_year": number(source.get("july_gni_reference_year"), int),
        "july_effective_date": source.get("july_effective_date"),
        "previous_january_income_group": previous_january,
        "previous_july_income_group": january,
        "january_transition_direction": january_direction,
        "july_transition_direction": july_direction,
        "january_transition": None if january_direction is None else january_direction != "stable",
        "july_transition": None if july_direction is None else july_direction != "stable",
        "july_baseline_boundary_event": year == STUDY.start and july_direction in ("up", "down"),
    }


def check_counts(local, world, label, *, complete):
    for metric in COUNTS:
        value = local[metric]
        total = world[metric]
        if complete and (value is None or total is None):
            raise ValueError(f"Missing a required publication count: {label}, {metric}.")
        if value is not None and (value < 0 or total is None or value > total):
            raise ValueError(f"Invalid country/world publication count: {label}, {metric}.")
    for values in (local, world):
        for smaller, larger in (
            ("ai_publications", "science_publications"),
            ("strict_ai_publications", "ai_publications"), ("articles_publications", "science_publications"),
            ("ai_articles_publications", "articles_publications"), ("ai_articles_publications", "ai_publications"),
            ("fractional_science_publications", "science_publications"),
            ("fractional_ai_publications", "fractional_science_publications"),
            ("fractional_ai_publications", "ai_publications"),
        ):
            if values[smaller] is not None and (values[larger] is None or values[smaller] > values[larger]):
                raise ValueError(f"Unmatched publication counting universe: {label}, {smaller}.")


def build_rows(countries, sources):
    whole, fractional, wdi, income, uis, ext_counts, ext_wdi = sources
    archive_2025 = {key: {metric: source[column] for metric, column in EXTENSION_COUNTS.items()}
                    for key, source in ext_counts.items()}
    rows = {}
    for country, year in product(countries, (*YEARS, EXTENSION_YEAR)):
        iso2, iso3 = country["iso2"], country["iso3"]
        key, code_year, world_key = (iso2, year), (iso3, year), ("world", year)
        extension = year == EXTENSION_YEAR
        if extension:
            wdi_source = dict(ext_wdi.get(code_year, {}))
            wdi_source["real_gdp_per_capita_ppp"] = wdi_source.get("gdp_per_capita_ppp")
            local = published_counts(archive_2025.get(key, {}), {})
            world = published_counts(archive_2025[world_key], {})
        else:
            wdi_source = wdi[code_year]
            local = published_counts(whole[key], fractional[key])
            world = published_counts(whole[world_key], fractional[world_key])
        check_counts(local, world, key, complete=not extension)
        economics = {metric: number(wdi_source.get(metric), int if metric == "population" else float)
                     for metric in INDICATORS}
        for metric in ("population", "real_gdp_per_capita_ppp"):
            value = economics[metric]
            if (value is None and not extension) or (value is not None and value <= 0):
                raise ValueError(f"Invalid required size measure: {key}, {metric}.")
        supplementary = {}
        for metric in R_AND_D:
            uis_source = uis.get((iso3, year, metric), {})
            supplementary[f"{metric}_uis"] = number(uis_source.get("uis_value"))
            supplementary[f"{metric}_uis_qualifier"] = uis_source.get("uis_qualifier")
        rows[key] = {
            **country, "year": year, "period": period(year),
            **build_income(year, country, income.get(code_year, {}), income.get((iso3, year - 1), {})),
            **economics, **supplementary, **local, **{f"world_{metric}": value for metric, value in world.items()},
            **{f"missing_{metric}": value is None for metric, value in economics.items()},
            "missing_science_publications": local["science_publications"] is None,
            "missing_fractional_counts": local["fractional_science_publications"] is None,
            "missing_field_counts": extension,
            "missing_july_income_group": extension,
        }
    for (country, year), row in rows.items():
        prior = rows.get((country, year - 1), {})
        add_metrics(row, prior)
        for lag in (1, 2):
            lagged = rows.get((country, year - lag), {})
            row.update({f"{measure}_lag{lag}": lagged.get(measure) for measure in LAG_MEASURES})
    return rows


def add_metrics(row, previous):
    science, ai, population = row["science_publications"], row["ai_publications"], row["population"]
    row.update({
        "research_intensity": ratio(science, population, 1_000_000),
        "fractional_research_intensity": ratio(row["fractional_science_publications"], population, 1_000_000),
        "science_global_share_pct": ratio(science, row["world_science_publications"], 100),
        "ai_global_share_pct": ratio(ai, row["world_ai_publications"], 100),
        "fractional_science_global_share_pct": ratio(
            row["fractional_science_publications"], row["world_fractional_science_publications"], 100
        ),
    })
    for prefix, numerator, denominator in (
        ("ai", "ai_publications", "science_publications"),
        ("strict_ai", "strict_ai_publications", "science_publications"),
        ("ai_articles", "ai_articles_publications", "articles_publications"),
        ("fractional_ai", "fractional_ai_publications", "fractional_science_publications"),
    ):
        share = ratio(row[numerator], row[denominator], 100)
        world_share = ratio(row[f"world_{numerator}"], row[f"world_{denominator}"], 100)
        row[f"{prefix}_national_share_pct"] = share
        row[f"{prefix}_world_share_pct"] = world_share
        row[f"{prefix}_relative_specialization"] = ratio(share, world_share)
    for measure in GROWTH_MEASURES:
        row[f"{measure}_growth_pct"] = growth(row[measure], previous.get(measure))
    for measure in LOGS:
        level = log_level(row[measure])
        row[f"log_{measure}"] = level
        row[f"delta_log_{measure}"] = difference(level, previous.get(f"log_{measure}"))
    row["research_economic_growth_gap_pp"] = difference(
        row["research_intensity_growth_pct"], row["real_gdp_per_capita_ppp_growth_pct"]
    )


def field_rows(countries, panel):
    names = json.loads(FIELD_MANIFEST.read_text())["field_names"]
    scopes = [country["iso2"] for country in countries] + ["world"]
    expected = set(product(scopes, YEARS, names))
    fields = index_rows(read_csv(PHASE7 / "openalex_field_counts.csv"), ("scope", "year", "field_id"),
                        "Fields", expected)
    actual_exclusions = Counter()
    totals = Counter()
    for (scope, year, field), row in fields.items():
        corrected, raw = int(row["scientific_publications"]), int(row["api_count"])
        name = "Unclassified" if field == "unknown" else names[field]
        if row["period"] != period(year) or row["field_name"] != name or not 0 <= corrected <= raw:
            raise ValueError(f"Invalid field source: {scope}, {year}, {field}.")
        totals[scope, year] += corrected
        if raw != corrected:
            actual_exclusions[scope, year, field] = raw - corrected
    ledger = Counter((r["scope"], int(r["year"]), r["primary_field_id"])
                     for r in read_csv(PHASE7 / "publisher_exclusion_ledger.csv"))
    if actual_exclusions != ledger:
        raise ValueError("Field count changes disagree with the publisher exclusion ledger.")

    rows = []
    for country, year in product(countries, YEARS):
        scope = country["iso2"]
        row = panel[scope, year]
        local_total, world_total = row["science_publications"], row["world_science_publications"]
        if (totals[scope, year], totals["world", year]) != (local_total, world_total):
            raise ValueError(f"Field shares do not reconcile to total science outputs: {scope}, {year}.")
        for field in names:
            local = int(fields[scope, year, field]["scientific_publications"])
            world = int(fields["world", year, field]["scientific_publications"])
            if local > world:
                raise ValueError(f"A national field count exceeds the world total: {scope}, {year}, {field}.")
            local_share, world_share = ratio(local, local_total, 100), ratio(world, world_total, 100)
            rows.append({
                "iso2": scope, "iso3": country["iso3"], "year": year, "period": period(year),
                "field_id": field, "field_name": fields[scope, year, field]["field_name"],
                "field_publications": local, "world_field_publications": world,
                "field_share_pct": local_share, "world_field_share_pct": world_share,
                "relative_field_specialization": ratio(local_share, world_share) if field != "unknown" else None,
            })
    return rows


def transition_outputs(countries, rows):
    events = []
    trajectories = []
    for country in countries:
        scope, iso3 = country["iso2"], country["iso3"]
        aligned = {}
        for alignment in ("july", "january"):
            match = []
            for year in STUDY:
                row = rows[scope, year]
                if row[f"{alignment}_transition"]:
                    match.append({
                        "iso2": scope, "iso3": iso3, "country": country["country"], "year": year,
                        "alignment": alignment, "previous_group": row[f"previous_{alignment}_income_group"],
                        "income_group": row[f"{alignment}_income_group"],
                        "direction": row[f"{alignment}_transition_direction"], "fiscal_year": row[f"{alignment}_fiscal_year"],
                        "effective_date": row["july_effective_date"] if alignment == "july"
                        else row["january_classification_effective_date"],
                        "gni_reference_year": row[f"{alignment}_gni_reference_year"],
                        "study_boundary": year == STUDY.start,
                    })
            aligned[alignment] = match
            events.extend(match)
        windows = (
            ("july", STUDY.start, aligned["july"]),
            ("july_post_baseline", STUDY.start + 1, [e for e in aligned["july"] if not e["study_boundary"]]),
            ("january", STUDY.start, aligned["january"]),
        )
        for alignment, start, match in windows:
            counts = Counter(row["direction"] for row in match)
            category = "stable"
            if len(counts) == 2:
                category = "reversal"
            elif len(match) > 1:
                category = "repeated_same_direction"
            elif len(match) == 1:
                category = {"up": "upward", "down": "downward"}[match[0]["direction"]]
            trajectories.append({
                "iso2": scope, "iso3": iso3, "country": country["country"], "region": country["region"],
                "classification_window": alignment, "first_year": start, "last_year": STUDY.stop - 1,
                "upward_events": counts["up"], "downward_events": counts["down"],
                "transition_events": len(match), "trajectory": category,
            })

    previous = read_csv(ROOT / "data/phase6/income_transitions.csv")
    frozen = {(r["iso3"], int(r["calendar_year"]), r["january_income_group"], r["july_income_group"],
               r["transition_direction"], r["effective_date"]) for r in previous}
    current = {(r["iso3"], r["year"], r["previous_group"], r["income_group"], r["direction"], r["effective_date"])
               for r in events if r["alignment"] == "july"}
    if current != frozen or len(current) != len(previous):
        raise ValueError("July transition events differ from the verified Phase 6 ledger.")
    return events, trajectories


def missingness(panels):
    counts = []
    for label, rows in panels.items():
        for column in rows[0]:
            missing = sum(row[column] is None or row[column] == "" for row in rows)
            counts.append({
                "period": label, "variable": column, "rows": len(rows), "observed": len(rows) - missing,
                "missing": missing,
            })
    return counts


def main():
    pinned = verified_sources()
    countries = read_csv(COUNTRIES)
    panel = build_rows(countries, input_tables(countries))
    fields = field_rows(countries, panel)
    events, trajectories = transition_outputs(countries, panel)
    panels = {label: [row for row in panel.values() if row["period"] == label]
              for label in ("primary", "baseline", "extension")}
    tables = {
        "panel_2015_2024": panels["primary"], "baseline_2012_2014": panels["baseline"],
        "extension_2025": panels["extension"],
        "field_panel_2015_2024": [r for r in fields if r["period"] == "primary"],
        "field_baseline_2012_2014": [r for r in fields if r["period"] == "baseline"],
        "income_transitions": events, "income_trajectories": trajectories,
        "missing_data": missingness(panels),
    }
    fingerprints = {}
    for name, rows in tables.items():
        path = DATA / f"{name}.csv"
        write_csv(path, rows)
        fingerprints[path.name] = {"rows": len(rows), "sha256": sha256(path)}
        print(f"{name}: {len(rows)} rows")
    write_json(DATA / "quality_manifest.json", {
        "source_commit": pinned["source_commit"], "source_checksums_file": CHECKSUMS.name,
        "source_checksums_sha256": sha256(CHECKSUMS), "source_files_verified": len(pinned["sha256"]),
        "cash_spent_usd": 0, "openalex_requests": 0, "api_requests": 0,
        "countries": len(countries), "primary_country_years": len(panels["primary"]),
        "baseline_country_years": len(panels["baseline"]),
        "primary_inputs_observed": {
            column: sum(row[column] is not None for row in panels["primary"])
            for column in (*INDICATORS, "research_intensity", "real_gdp_per_capita_ppp_growth_pct",
                           "real_gdp_per_capita_ppp_lag1", "real_gdp_per_capita_ppp_lag2",
                           "delta_log_real_gdp_per_capita_ppp_lag2")
        },
        "extension_countries_with_publications": sum(not r["missing_science_publications"] for r in panels["extension"]),
        "transition_events": {alignment: sum(r["alignment"] == alignment for r in events)
                              for alignment in ("july", "january")},
        "outputs": fingerprints,
    })


if __name__ == "__main__":
    main()
