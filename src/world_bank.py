"""Read historical income classifications and indicator ZIPs from the World Bank."""

import csv
import io
import zipfile

import openpyxl

INCOME_LABELS = {
    "L": "low_income",
    "LM": "lower_middle_income",
    "UM": "upper_middle_income",
    "H": "high_income",
}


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
