# Data dictionary

## Phase 6 datasets

| File | Key | Contents |
| --- | --- | --- |
| [countries.csv](../config/countries.csv) | `iso2` | ISO alpha-2 code used by OpenAlex, ISO alpha-3 code used by the World Bank, display name, geographic region and verified fixed FY2016 income group. |
| [income_history.csv](../data/phase6/income_history.csv) | `iso3`, `calendar_year` | Country metadata, fixed FY2015 alternative, July and January classifications, fiscal-year labels, GNI reference year and flags. Contains 180 classification observations. |
| [income_transitions.csv](../data/phase6/income_transitions.csv) | `iso3`, `calendar_year` | Income history restricted to years in which the July group differs from the January group. |
| [baseline_country_year.csv](../data/phase6/baseline_country_year.csv) | `iso3`, `year` | Population, real GDP per capita PPP, OpenAlex publications, annual research intensity and publication count provenance for 2012–2014. |
| [baseline_profiles.csv](../data/phase6/baseline_profiles.csv) | `iso3` | Country means of the annual baseline measures, pooled research intensity and standardized logs of the three peer-screen variables. |
| [baseline_peer_distances.csv](../data/phase6/baseline_peer_distances.csv) | `country_a`, `country_b` | One row per cross-region pair in the same FY2016 category, with signed standardized gaps and a baseline similarity flag. |
| [phase6_inputs.json](../data/phase6/phase6_inputs.json) | Source-dependent | Verified source checksums, workbook extracts by fiscal year, baseline economic values, OpenAlex grouped counts, timestamps, live allowance evidence and overlap checks. |

Income values use `low_income`, `lower_middle_income`, `upper_middle_income` and `high_income`. `july_fiscal_year` is calendar year + 1. `january_fiscal_year` is calendar year. `gni_reference_calendar_year` is the calendar year used for the July group and is calendar year − 1. `effective_date` is ISO 8601. `transition_direction` is `up`, `down` or `stable`. `baseline_boundary_event` marks upward or downward events in July 2015.

Population is a person count and GDP per capita PPP is in constant 2021 international dollars. Scientific publications are whole attributed work counts. Annual research intensity is publications per million residents. Pooled baseline intensity uses the three-year sum of publications and the three-year sum of population. The distance is the root mean square of the three signed standardized log gaps. A pair passes the baseline screen at root mean square ≤ 1 and maximum absolute standardized gap ≤ 1.5.

Archived inputs in [data/processed](../data/processed/) are provenance and reuse candidates. Their coverage and definitions are recorded in the [methodology amendment](methodology_amendment.md). The 180-row merged analytical panel is a Phase 8 product. Any missing source value in that panel will be null, with its coverage documented.

## Phase 7 source tables

| File | Key | Contents |
| --- | --- | --- |
| [openalex_annual_counts.csv](../data/phase7/openalex_annual_counts.csv) | `scope`, `year` | Corrected whole counts for science, AI, strict AI, articles and AI articles. Each metric has its source category and number of publisher exclusions. |
| [openalex_field_counts.csv](../data/phase7/openalex_field_counts.csv) | `scope`, `year`, `field_id` | Raw API count and corrected science count per OpenAlex primary field. `unknown` represents unclassified publications. |
| [openalex_fractional_counts.csv](../data/phase7/openalex_fractional_counts.csv) | `scope`, `year` | Corrected science and primary AI credit. Countries receive 1/k per work with k recorded countries. The world counts each work with at least one recorded country once. |
| [openalex_archive_reconciliation.csv](../data/phase7/openalex_archive_reconciliation.csv) | `scope`, `year`, `metric` | Archived and current unadjusted overlap count for query validation. |
| [publisher_exclusion_ledger.csv](../data/phase7/publisher_exclusion_ledger.csv) | `work_id`, `scope`, `year` | Confirmed abstract removal per count, field and fractional credit, with publisher evidence. |
| [world_bank_indicators.csv](../data/phase7/world_bank_indicators.csv) | `iso3`, `year` | Nine World Development Indicators. Source blanks are missing observations. |
| [income_source_history.csv](../data/phase7/income_source_history.csv) | `iso3`, `year` | January and July labels and fiscal years, July effective date and GNI reference year, and the fixed FY2015 and FY2016 income groups. |
| [external_publication_benchmarks.csv](../data/phase7/external_publication_benchmarks.csv) | `source`, `scope`, `year` | NSF and World Bank science counts by release and counting basis. In this table, `scope` uses ISO alpha-3 and `WLD`. |
| [uis_research_inputs.csv](../data/phase7/uis_research_inputs.csv) | `iso3`, `year`, `indicator_id` | Direct UNESCO R&D values with published qualifiers and notes alongside the matching World Bank value where available. |
| [cset_ai_benchmark.csv](../data/phase7/cset_ai_benchmark.csv) | `iso3`, `year` | The CSET all-field AI article measure and CSET's completeness flag. |

OpenAlex `scope` uses ISO alpha-2 or `world`. `period` is `baseline` (2012–2014) or `primary` (2015–2024). A source value of `verified_archive` denotes an archived figure or a matching current grouped count. `phase7_field_total` is a science total derived from the matching field response. `phase7_grouped` denotes a new annual aggregate for an uncovered or refreshed scope. Publisher adjustments are tracked in separate columns. Primary AI uses any assigned OpenAlex topic in subfield 1702. Strict AI requires the primary topic to be in that subfield.

World Bank GDP per capita PPP uses constant 2021 international dollars. Atlas GNI per capita uses current US dollars. Real GNI per capita uses constant 2015 US dollars. GDP growth, GDP per capita growth, R&D expenditure and internet use are percentages. Researcher density is full-time equivalents per million inhabitants. [Source versions and metadata](../data/phase7/external_source_manifest.json) · [Coverage report](phase7_collection.md)
