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

## Phase 2 publication datasets

The same schemas are used in `data/processed/phase2/primary/` and `data/processed/phase2/extension/`. Parquet field types and names are defined in [the preparation script](../src/prepare_publications.py).

| File | Row key | Contents |
| --- | --- | --- |
| `publications.parquet` | `work_id` | OpenAlex ID, normalized DOI, title, year/date, work type, topical subfields and the three AI flags, two affiliation-country lists, authorship coverage and truncation flags, and first-author metadata. `retraction_verified_by` records whether eligibility was checked from the exported field or the archived extraction filter. |
| `authorships.parquet` | `work_id`, `byline_index` | Authorship in original OpenAlex list order, with positions, author and institution identifiers, country lists, corresponding-author indicator, and raw affiliation text for later validation. An empty country list leaves the author’s institutional country unresolved. Missing author IDs do not erase authorships. |
| `publication_country.parquet` | `work_id`, `country` | One link per focal country with a recorded affiliation on the publication. Stores eligibility variants, fractional credit, collaboration category, foreign and unresolved partners, confirmation of cross-border co-authorship, and nullable local first-author flags. |

`ai_primary`, `ai_strict` and `ai_expanded` are the protocol definitions. `api_author_countries` aggregates the OpenAlex authorship country field. `countries` also incorporates countries listed on matched institutions. `api_focal_membership` identifies links supported directly by the API authorship country field. `fractional_credit` is one divided by the number of distinct recorded countries on the work, including non-focal countries and countries without a UNCTAD match.

`first_author_local_inclusive` is true with a recorded focal-country affiliation. `first_author_local_exclusive` is true with exactly the focal country and adequate affiliation coverage. An explicitly foreign affiliation resolves exclusive status as false. A null flag represents insufficient evidence for that definition. First-author leadership uses confirmed cross-border co-authorship among distinct byline entries.

`collaboration` is one of `domestic`, `south_south`, `north_south` or `unknown`. `mixed_north_south_partners` flags both a known developed and known developing foreign partner. `single_author_multinational_only` flags the cases where one byline author carries the focal-country and foreign evidence and a cross-border pair of authors cannot be confirmed.

## Phase 2 country-year inputs

`country_year_2016_2024.csv` and `country_year_2025.csv` match the period-specific `country_year.parquet` files. The row key is `country` (ISO2) and `year`. Both use the same schema.

| Column group | Meaning |
| --- | --- |
| Country and baseline fields | ISO2, ISO3, country name, region, FY2016 income group, and 2013–2015 means of population, PPP GDP per capita and eligible scientific output. |
| World Bank fields | Annual inputs listed above. Blank values preserve source gaps. |
| `*_api` and `*_world_api` | National and worldwide grouped whole counts. Article-only columns use articles in both numerators and denominators. |
| `ai_*_local` | Whole counts from the local work–country links by AI definition, including a primary article-only count. |
| `primary_collaboration_*_local` | Primary-AI counts in the four exclusive collaboration categories. Their sum is the local primary-AI count. The other collaboration flags may overlap. |
| `primary_local_first_*_numerator_local` and `*_denominator_local` | Inclusive or exclusive local first-author counts and their eligible bases among confirmed cross-border works. Each denominator counts links with that status known. |
| `ai_*_fractional_local` | Sum of country credits by AI definition. Treat these as fractional publication output; the panel’s scientific-output denominators use whole counts. |

The [count reconciliation](../outputs/tables/phase2_count_reconciliation.csv) compares each local AI definition with its focal-country aggregate. `corpus_api_minus_grouped` uses the original API country field, and `institution_country_increment` measures any additional link based on recorded institution codes. The [data quality report](../outputs/reports/phase2_data_quality.json) contains coverage, exclusions, duplicate checks and missing-data counts. The local `shared_doi_audit.parquet` stores candidate records for review by DOI.

## Final paper tables

The [package index](phase5_output_index.md) links the eight paper tables and six figures. The `support_*.csv` files in `outputs/tables/final` preserve the annual and pooled-period metrics, country changes, regional summaries and peer matches used in the report and figure generation. Percentage-valued shares have the suffix `_pct`. A share change has units of percentage points. `relative_specialization` is a unitless ratio to the worldwide AI share. `ai_per_million` uses annual population or the sum of annual population exposures within a pooled period.

For the final reporting tables, the verified publisher correction removes two source-confirmed 2017 conference abstracts from the affected South African and worldwide scientific counts. The primary AI subset and the leadership and collaboration measures retain their original counts. Table 8 labels which metadata completeness measures are from the frozen corpus and which counts reflect the verified exclusion. The [publisher exclusion table](../outputs/tables/phase4/publisher_exclusion_impact.csv) records the exact corrections.
