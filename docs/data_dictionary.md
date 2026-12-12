# Data dictionary

## OpenAlex aggregate inputs

| File | Row unit | Variables |
| --- | --- | --- |
| `scout_publication_counts.csv` | Study country and publication year | `country` is ISO2. `total_publications` counts eligible articles and conference papers. `ai_publications` counts the subset assigned any topic in AI subfield 1702. A multinational work can count once in each represented country. |
| `scout_publication_counts_world.csv` | Publication year | Equivalent worldwide totals and primary AI counts. Each eligible OpenAlex work counts once, and worldwide totals include works with missing country affiliations. |
| `scout_baseline_research_output.csv` | Study country | `baseline_research_output` is the arithmetic mean of eligible total publication counts in 2013, 2014 and 2015. |

The `scout_` tables were retrieved anonymously from the official API. Phase 1 checked the saved tables against the original cached responses. Source timestamps, filters and annual buckets are preserved in [the original query manifest](../outputs/reports/openalex_scout_counts.json). Publication-level reconciliation takes place during data preparation.

| File | Row unit | Variables |
| --- | --- | --- |
| `baseline_publication_counts.csv` | Study country and baseline publication year, 2013–2015 | `country` (ISO2), `year` and `total_publications` (eligible whole-count works), unpacked from the cached responses. |
| `publication_sensitivity_counts.csv` | Study country or world and publication year, 2016–2024 | `scope` (ISO2, or `world`), `year`, `total_publications`, `primary_ai_publications`, `strict_ai_publications`, `expanded_ai_publications`, `total_articles`, and `primary_ai_articles`. The article counts exclude conference papers. All values use whole counts. |
| `publication_counts_2025.csv` | Study country or world in 2025 | Same columns and definitions as `publication_sensitivity_counts.csv`, with all 2025 counts retrieved separately from the primary published totals. |

The sensitivity publication-count tables use the three AI definitions in the protocol. They supply whole-count denominators for specialization and article-only sensitivity checks. Fractional specialization requires a separate denominator based on fractional weights.

## World Bank indicators

`worldbank_indicators.csv` has one row per study country (ISO3) and year (2013–2024). `worldbank_indicators_2025.csv` uses the same schema for 2025. A blank cell is a missing source value.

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
