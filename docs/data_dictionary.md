# Data dictionary

## Preliminary OpenAlex tables

| File | Row unit | Variables |
| --- | --- | --- |
| `scout_publication_counts.csv` | Study country and publication year | `country` is ISO2. `total_publications` counts eligible articles and conference papers. `ai_publications` counts the subset assigned any topic in AI subfield 1702. A multinational work can count once in each represented country. |
| `scout_publication_counts_world.csv` | Publication year | Equivalent worldwide totals and primary AI counts. Each eligible OpenAlex work counts once, and worldwide totals include works with missing country affiliations. |
| `scout_baseline_research_output.csv` | Study country | `baseline_research_output` is the arithmetic mean of eligible total publication counts in 2013, 2014 and 2015. |

The collection code also writes authenticated versions of these tables with the same schemas and the `scout_` prefix removed.

## World Bank indicators

`worldbank_indicators.csv` has one row per study country (ISO3) and year (2013–2024). A blank cell is a missing source value.

| Column | World Bank indicator | Unit |
| --- | --- | --- |
| `population` | SP.POP.TOTL | People |
| `gdp_per_capita_ppp` | NY.GDP.PCAP.PP.KD | Constant international dollars, per person |
| `gdp_ppp` | NY.GDP.MKTP.PP.KD | Constant international dollars |
| `rd_expenditure_pct_gdp` | GB.XPD.RSDV.GD.ZS | Percent of GDP |
| `researchers_per_million` | SP.POP.SCIE.RD.P6 | Researchers in R&D per million people |
| `internet_use_pct` | IT.NET.USER.ZS | Percent of population |

## UNCTAD crosswalk

`unctad_development_status.csv` records the source economy name and `m49` membership code, the mapped ISO2 code where available, and `development_group` (`developing` or `developed`). Read `m49` as text to preserve leading zeros and UNCTAD-specific suffixes.
