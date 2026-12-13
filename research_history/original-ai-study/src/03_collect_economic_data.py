"""Rebuild the study's World Bank indicators and UNCTAD country crosswalk."""

import csv
import hashlib
import io
import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from urllib.request import urlopen

import openpyxl
import pycountry
import yaml

ROOT = Path(__file__).resolve().parents[1]
HISTORY_URL = "https://ddh-openapi.worldbank.org/resources/DR0095334/download"
UNCTAD_URL = (
    "https://unctadstat.unctad.org/EN/Classifications/"
    "Dim_Countries_Hierarchy_UnctadStat_All_Flat.csv"
)
CSET_SOURCES = {
    "cset_country_ai_activity.zip": (
        "https://zenodo.org/records/22772306/files/cat.zip",
        "1.12.0",
        "59145397e3fa92d327eba8838915d175",
    ),
    "cset_cross_border.zip": (
        "https://zenodo.org/records/24762756/files/country_research_collaborations.zip",
        "1.15.0",
        "52fadb8e0b5db23dda381f2c3f6ab64b",
    ),
}
INCOME_LABELS = {
    "L": "low_income",
    "LM": "lower_middle_income",
    "UM": "upper_middle_income",
    "H": "high_income",
}


def cached_source(relative_path, url, manifest, version=None, expected_md5=None):
    path = ROOT / relative_path
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".tmp")
        try:
            with urlopen(url, timeout=60) as response, partial.open("wb") as output:
                shutil.copyfileobj(response, output)
            if expected_md5 and hashlib.md5(partial.read_bytes()).hexdigest() != expected_md5:
                raise ValueError(f"Checksum mismatch for {relative_path}")
            partial.replace(path)
        finally:
            partial.unlink(missing_ok=True)
    content = path.read_bytes()
    if expected_md5 and hashlib.md5(content).hexdigest() != expected_md5:
        raise ValueError(f"Checksum mismatch for cached file {relative_path}")
    manifest[relative_path] = {
        "url": url,
        "sha256": hashlib.sha256(content).hexdigest(),
        "cached_file_date_utc": datetime.fromtimestamp(
            path.stat().st_mtime, timezone.utc
        ).date().isoformat(),
    }
    if version:
        manifest[relative_path]["version"] = version
    return path


def read_income_groups(path, fiscal_year):
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = iter(workbook["Country Analytical History"].values)
        header = next(row for row in rows if row[1] == "Bank's fiscal year:")
        column = header.index(fiscal_year)
        return {row[0]: INCOME_LABELS[row[column]] for row in rows if row[column] in INCOME_LABELS}
    finally:
        workbook.close()


def series_from_zip(path, iso3_codes, years, indicator):
    with zipfile.ZipFile(path) as archive:
        filename, = (name for name in archive.namelist() if name.startswith("API_"))
        with archive.open(filename) as stream:
            reader = csv.reader(io.TextIOWrapper(stream, encoding="utf-8-sig"))
            version = next(row[1] for row in reader if row and row[0] == "Last Updated Date")
            header = next(row for row in reader if row and row[0] == "Country Name")
            country_column = header.index("Country Code")
            indicator_column = header.index("Indicator Code")
            year_columns = {year: header.index(str(year)) for year in years}
            values = {}
            for row in reader:
                if row and row[country_column] in iso3_codes:
                    if row[indicator_column] != indicator:
                        raise ValueError(f"Unexpected indicator in {path}")
                    values.update({(row[country_column], y): row[i] for y, i in year_columns.items()})
    if len(values) != len(iso3_codes) * len(year_columns):
        raise ValueError(f"Missing country-year rows for {indicator}")
    return version, values


def write_csv(path, rows, fields):
    path = ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_suffix(".tmp")
    with partial.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    partial.replace(path)


def write_unctad(path, countries):
    groups = {"1400": "developing", "1500": "developed"}
    with path.open(newline="", encoding="utf-8-sig") as stream:
        members = [row for row in csv.DictReader(stream) if row["Parent_Code"] in groups]
    membership_counts = {}
    result = []
    for row in members:
        numeric = row["Child_Code"]
        economy = pycountry.countries.get(numeric=numeric)
        iso2 = economy.alpha_2 if economy else ""
        if iso2 and iso2 in membership_counts:
            raise ValueError(f"Multiple UNCTAD development groups for {iso2}")
        if iso2:
            membership_counts[iso2] = groups[row["Parent_Code"]]
        result.append({
            "iso2": iso2, "m49": numeric, "economy": row["Child_Label"],
            "development_group": groups[row["Parent_Code"]],
        })
    if any(membership_counts.get(row["iso2"]) != "developing" for row in countries):
        raise ValueError("A focal country did not match a UNCTAD developing economy")
    write_csv("data/validation/unctad_development_status.csv", result, result[0].keys())


def main():
    config = yaml.safe_load((ROOT / "config/research_config.yaml").read_text())
    with (ROOT / "config/countries.csv").open(newline="") as stream:
        countries = list(csv.DictReader(stream))
    iso3_codes = {row["iso3"] for row in countries}
    baseline = range(config["baseline_years"][0], config["baseline_years"][1] + 1)
    study_end = config["study_years"][1]
    extension_year = config["sensitivity_year"]
    years = [*range(baseline.start, study_end + 1), extension_year]
    manifest = {}
    history = cached_source("data/raw/worldbank/historical_income.xlsx", HISTORY_URL, manifest)
    income = read_income_groups(history, config["income_classification"])
    manifest["data/raw/worldbank/historical_income.xlsx"]["fiscal_year_used"] = (
        config["income_classification"]
    )
    series = {}
    for name, indicator in config["world_bank_indicators"].items():
        relative = f"data/raw/worldbank/{indicator}.zip"
        url = f"https://api.worldbank.org/v2/en/indicator/{indicator}?downloadformat=csv"
        path = cached_source(relative, url, manifest)
        release, values = series_from_zip(path, iso3_codes, years, indicator)
        manifest[relative]["version"] = release
        series[name] = values
    panel = [
        {"iso3": country["iso3"], "year": year, **{
            name: values[country["iso3"], year] for name, values in series.items()
        }}
        for country in countries for year in years
    ]
    for country in countries:
        iso3 = country["iso3"]
        country["baseline_income_group"] = income[iso3]
        for indicator in ("population", "gdp_per_capita_ppp"):
            values = [series[indicator][iso3, year] for year in baseline]
            country[f"baseline_{indicator}"] = f"{mean(map(float, values)):.6f}" if all(values) else ""
    unctad = cached_source("data/validation/unctad_group_memberships.csv", UNCTAD_URL, manifest)
    write_unctad(unctad, countries)
    for filename, (url, version, checksum) in CSET_SOURCES.items():
        cached_source(f"data/validation/{filename}", url, manifest, version, checksum)
    write_csv("config/countries.csv", countries, countries[0].keys())
    primary = [row for row in panel if row["year"] <= study_end]
    extension = [row for row in panel if row["year"] == extension_year]
    write_csv("data/processed/worldbank_indicators.csv", primary, panel[0].keys())
    write_csv(f"data/processed/worldbank_indicators_{extension_year}.csv", extension, panel[0].keys())
    (ROOT / "data/validation/source_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(
        f"Saved {len(primary)} primary and {len(extension)} extension World Bank rows "
        f"and verified FY2016 groups for {len(countries)} countries."
    )


if __name__ == "__main__":
    main()
