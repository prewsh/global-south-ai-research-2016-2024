"""Build expanded World Bank and public NSF source tables from frozen downloads."""

import argparse
import csv
import io
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from zipfile import ZipFile

from openpyxl import load_workbook

from build_phase6_baseline import COUNTRIES, INPUTS, STUDY, read_csv, sha256, write_csv
from collect_phase7_fields import DATA, YEARS
from openalex import CONFIG, ROOT, write_json
from world_bank import series_from_zip

RAW = ROOT / "data/raw/phase7"
WDI_ROOT = ROOT / "data/raw/worldbank"
WDI_URL = "https://api.worldbank.org/v2/en/indicator/{code}?downloadformat=csv"
ARCHIVED_SOURCES = ROOT / "data/validation/source_manifest.json"
MANIFEST = DATA / "external_source_manifest.json"
NSF_TOPICAL = "https://ncses.nsf.gov/pubs/nsb20257/assets/supplemental-tables/tables/"
NSF_SUMMARY = "https://ncses.nsf.gov/pubs/nsbsep20261/assets/"
NSF_FILES = {
    "nsf_sdisc_006.xlsx": NSF_TOPICAL + "nsb20257-tabsdisc-006.xlsx",
    "nsf_sdisc_021.xlsx": NSF_TOPICAL + "nsb20257-tabsdisc-021.xlsx",
    "nsbsep20261-supplemental.xlsx.zip": NSF_SUMMARY + (
        "supplemental-tables/nsbsep20261-supplemental-tables-figures-tables-excels.zip"
    ),
    "nsf_figure_29.xlsx": NSF_SUMMARY + (
        "discovery-r-d-activity-and-research-publications-2/figures/nsbsep20261-fig029.xlsx"
    ),
}
BENCHMARK = "IP.JRN.ARTC.SC"
UIS_URL = "https://download.uis.unesco.org/bdds/202611/SCN-SDG.zip"
UIS_INDICATORS = {"EXPGDP.TOT": "rd_expenditure_pct_gdp", "RESDEN.INHAB.TFTE": "researchers_per_million"}
CSET_PATH = ROOT / "data/validation/cset_country_ai_activity.zip"


def fetch(path, url):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        request = Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urlopen(request, timeout=60) as response:
            data = response.read()
        with ZipFile(io.BytesIO(data)) as archive:
            if not archive.namelist():
                raise ValueError(f"Unexpected ZIP response for {path.name}")
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(data)
        temporary.replace(path)
    return {
        "path": str(path.relative_to(ROOT)), "url": url, "sha256": sha256(path),
        "cached_file_mtime_utc": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
    }


def read_indicator(code, countries, phase6_sources):
    path = WDI_ROOT / f"{code}.zip"
    source = fetch(path, WDI_URL.format(code=code))
    exact = phase6_sources.get(source["path"])
    if exact and source["sha256"] != exact["sha256"]:
        raise ValueError(f"Cached {code} differs from the archived World Bank release.")
    version, values = series_from_zip(path, countries, YEARS, code)
    with ZipFile(path) as archive:
        metadata, = (member for member in archive.namelist() if member.startswith("Metadata_Indicator_"))
        with archive.open(metadata) as stream:
            rows = csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig"))
            record = next(row for row in rows if row["INDICATOR_CODE"] == code)
    return values, {
        **source, "version": version, "reused_archived_release": bool(exact),
        "indicator_name": record["INDICATOR_NAME"], "source_organization": record["SOURCE_ORGANIZATION"],
    }


def wdi_tables(countries, phase6_sources):
    sources, indicators = {}, {}
    codes = {row["iso3"] for row in countries}
    for metric, code in CONFIG["world_bank_indicators"].items():
        indicators[metric], sources[metric] = read_indicator(code, codes, phase6_sources)
    rows = [{
        "iso3": country["iso3"], "year": year,
        "period": "primary" if year in STUDY else "baseline",
        **{metric: values[country["iso3"], year] for metric, values in indicators.items()},
    } for country in countries for year in YEARS]
    return rows, sources


def unpack_income(countries):
    fiscal = json.loads(INPUTS.read_text())["world_bank"]["income_by_fiscal_year"]
    return [{
        "iso3": country["iso3"], "year": year, "january_fiscal_year": year, "july_fiscal_year": year + 1,
        "january_income_group": fiscal[str(year)][country["iso3"]],
        "july_income_group": fiscal[str(year + 1)][country["iso3"]],
        "july_effective_date": f"{year}-07-01", "july_gni_reference_year": year - 1,
        "fy2015_income_group": fiscal["2015"][country["iso3"]],
        "fy2016_income_group": country["fy2016_income_group"],
    } for country in countries for year in YEARS]


def workbook_rows(workbook, sheet):
    book = load_workbook(workbook, read_only=True, data_only=True)
    try:
        return list(book[sheet].values)
    finally:
        book.close()


def benchmark_row(source, scope, year, basis, count):
    if count in (None, "", "na", "NA", "s", "--"):
        count = ""
    elif not isinstance(count, (int, float, str)) or float(count) < 0:
        raise ValueError(f"Unusable benchmark count: {source}, {scope}, {year}")
    return {"source": source, "scope": scope, "year": year, "counting_basis": basis, "publications": count}


def benchmark_tables(countries, phase6_sources):
    names = {row["country"]: row["iso3"] for row in countries} | {"World": "WLD"}
    sources = {file: fetch(RAW / file, url) for file, url in NSF_FILES.items()}
    rows = []
    for name, table, basis in (
        ("nsf_sdisc_006.xlsx", "SDISC-6", "author_fractional"),
        ("nsf_sdisc_021.xlsx", "SDISC-21", "whole"),
    ):
        values = workbook_rows(RAW / name, f"Table {table}")
        columns = {int(year): index for index, year in enumerate(values[3]) if isinstance(year, (int, float))}
        dataset = [benchmark_row(f"NSF_{table}", names[row[0]], year, basis, row[columns[year]])
                   for row in values[4:] if row[0] in names for year in YEARS if year in columns]
        if len(dataset) != len(names) * 12 or sum(row["publications"] == "" for row in dataset):
            raise ValueError(f"Unexpected country-year gaps in NSF {table}.")
        rows.extend(dataset)

    summary = RAW / "nsbsep20261-supplemental.xlsx.zip"
    member = "nsbsep20261-tabs017.xlsx"
    with ZipFile(summary) as archive:
        values = workbook_rows(io.BytesIO(archive.read(member)), "Table S17")
    sources[summary.name]["member"] = member
    columns = {int(year): index for index, year in enumerate(values[3]) if isinstance(year, (int, float))}
    for heading, record in zip(values, values[1:]):
        if heading[0] in names and record[0] == "Total articles":
            rows.extend(benchmark_row("NSF_2026_S17", names[heading[0]], year, "whole", record[columns[year]])
                        for year in YEARS if year in columns)

    values = workbook_rows(RAW / "nsf_figure_29.xlsx", "Figure 29")
    if values[3][:2] != ("Publication year", "World"):
        raise ValueError("Unexpected NSF Figure 29 layout.")
    rows.extend(benchmark_row("NSF_2026_Figure29", "WLD", int(row[0]), "world_unique", row[1])
                for row in values[4:] if str(row[0]).isdigit() and int(row[0]) in YEARS)
    new_world = {(row["year"], row["publications"]) for row in rows if row["source"] == "NSF_2026_S17"
                 and row["scope"] == "WLD"}
    if any((row["year"], row["publications"]) not in new_world for row in rows
           if row["source"] == "NSF_2026_Figure29"):
        raise ValueError("The two NSF 2026 world benchmark tables disagree.")

    values, sources[BENCHMARK] = read_indicator(BENCHMARK, set(names.values()), phase6_sources)
    rows.extend(benchmark_row("WDI_IP.JRN.ARTC.SC", code, year, "author_fractional", values[code, year])
                for code in names.values() for year in YEARS)
    if len({(row["source"], row["scope"], row["year"]) for row in rows}) != len(rows):
        raise ValueError("Duplicate public benchmark row.")
    return rows, sources


def uis_research_inputs(countries, wdi):
    path = RAW / "uis_sdg95_202611.zip"
    source = fetch(path, UIS_URL)
    source["version"] = "2026-11"
    wdi_keys = {(row["iso3"], row["year"]): row for row in wdi}
    codes = {row["iso3"] for row in countries}
    data_member = "SCN-SDG_DATA_NATIONAL.csv"
    metadata_member = "SCN-SDG_METADATA.csv"
    source["members"] = [data_member, metadata_member]
    notes = defaultdict(set)
    values = {}
    with ZipFile(path) as archive:
        with archive.open(metadata_member) as stream:
            for row in csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")):
                if row["INDICATOR_ID"] in UIS_INDICATORS and row["COUNTRY_ID"] in codes and row["YEAR"].isdigit():
                    notes[row["INDICATOR_ID"], row["COUNTRY_ID"], int(row["YEAR"])].add(
                        f"{row['TYPE']}: {row['METADATA']}"
                    )
        with archive.open(data_member) as stream:
            for row in csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")):
                indicator, country, year = row["INDICATOR_ID"], row["COUNTRY_ID"], int(row["YEAR"])
                if indicator not in UIS_INDICATORS or (country, year) not in wdi_keys:
                    continue
                identity = indicator, country, year
                if identity in values or row["MAGNITUDE"] or float(row["VALUE"]) < 0:
                    raise ValueError(f"Unexpected UIS SDG 9.5 observation: {identity}")
                metric = UIS_INDICATORS[indicator]
                wdi_value = wdi_keys[country, year][metric]
                values[identity] = {
                    "iso3": country, "year": year, "indicator_id": indicator, "metric": metric,
                    "uis_value": row["VALUE"], "uis_qualifier": row["QUALIFIER"],
                    "uis_notes": " | ".join(sorted(notes[identity])), "world_bank_value": wdi_value,
                }
    return [values[identity] for identity in sorted(values)], source


def cset_ai_benchmark(countries, previous):
    relative = str(CSET_PATH.relative_to(ROOT))
    archived = previous[relative]
    source = fetch(CSET_PATH, archived["url"])
    if source["sha256"] != archived["sha256"]:
        raise ValueError("CSET Country AI Activity Metrics checksum disagrees with the archived release.")
    source["version"] = archived["version"]
    source["member"] = "cat/publications_yearly_articles.csv"
    codes = {row["country"]: row["iso3"] for row in countries}
    matches = {}
    with ZipFile(CSET_PATH) as archive, archive.open(source["member"]) as stream:
        for row in csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")):
            if row["field"] != "All" or row["country"] not in codes or int(row["year"]) not in YEARS:
                continue
            code, year = codes[row["country"]], int(row["year"])
            if (code, year) in matches:
                raise ValueError("Duplicate CSET AI country-year.")
            matches[code, year] = {
                "iso3": code, "year": year, "cset_all_ai_articles": int(row["num_articles"]),
                "complete": row["complete"].lower() == "true",
            }
    return [matches[key] for key in sorted(matches)], source


def build_sources():
    countries = read_csv(COUNTRIES)
    previous = json.loads(ARCHIVED_SOURCES.read_text())
    wdi, world_bank_sources = wdi_tables(countries, previous)
    benchmarks, public_sources = benchmark_tables(countries, previous)
    uis, uis_source = uis_research_inputs(countries, wdi)
    cset, cset_source = cset_ai_benchmark(countries, previous)
    tables = {
        "world_bank_indicators": wdi, "income_source_history": unpack_income(countries),
        "external_publication_benchmarks": benchmarks, "uis_research_inputs": uis,
        "cset_ai_benchmark": cset,
    }
    for name, rows in tables.items():
        write_csv(DATA / f"{name}.csv", rows)
    years = {row["year"] for row in wdi}
    if years != set(YEARS) or len({(r["iso3"], r["year"]) for r in wdi}) != len(countries) * len(YEARS):
        raise ValueError("Unexpected WDI country-year coverage.")

    return {
        "world_bank_indicators": world_bank_sources, "publication_benchmarks": public_sources,
        "uis_research_inputs": uis_source, "cset_ai_benchmark": cset_source,
        "uis_additional_values_in_primary_period": dict(Counter(
            row["metric"] for row in uis if row["year"] in STUDY and row["world_bank_value"] == ""
        )),
        "income_source": {"path": str(INPUTS.relative_to(ROOT)), "sha256": sha256(INPUTS)},
        "wdi_core_years_with_values": {
            metric: sum(row[metric] != "" for row in wdi if row["year"] in STUDY)
            for metric in CONFIG["world_bank_indicators"]
        },
        "benchmark_rows_with_values": dict(Counter(row["source"] for row in benchmarks if row["publications"] != "")),
        "outputs": {
            f"{name}.csv": {"rows": len(rows), "sha256": sha256(DATA / f"{name}.csv")}
            for name, rows in tables.items()
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", action="store_true")
    if parser.parse_args().collect:
        write_json(MANIFEST, build_sources())
    manifest = json.loads(MANIFEST.read_text())
    for filename, metadata in manifest["outputs"].items():
        path = DATA / filename
        if len(read_csv(path)) != metadata["rows"] or sha256(path) != metadata["sha256"]:
            raise ValueError(f"Frozen source table failed verification: {filename}")
        print(f"{filename}: {metadata['rows']} rows")


if __name__ == "__main__":
    main()
