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

Archived inputs in [data/processed](../data/processed/) are provenance and reuse candidates. Their coverage and definitions are recorded in the [methodology amendment](methodology_amendment.md). The 180-row merged analytical panel is available with its missing-value checks. [Phase 8 preparation](phase8_preparation.md)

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

## Phase 8 analytical panels

The [primary panel](../data/phase8/panel_2015_2024.csv), [baseline](../data/phase8/baseline_2012_2014.csv) and [extension](../data/phase8/extension_2025.csv) have the same columns, keyed by `iso2` (or `iso3`) and `year`. The [primary](../data/phase8/field_panel_2015_2024.csv) and [baseline](../data/phase8/field_baseline_2012_2014.csv) field panels add `field_id` to that key. The [events table](../data/phase8/income_transitions.csv) adds `alignment` to the country-year key and preserves the effective date recorded for each move. The [trajectory table](../data/phase8/income_trajectories.csv) uses `iso2` and `classification_window`. [Validation details](phase8_preparation.md)

| Columns | Units and interpretation |
| --- | --- |
| `fy2016_income_group`, `fy2015_income_group` | Fixed baseline group and alternative group for comparison. |
| `january_*`, `july_*`, `previous_*_income_group` | Income class, its World Bank fiscal year, effective date, GNI reference year and change from the previous observation under the same alignment. The previous July group is observed in January of the current calendar year. |
| Source indicators and `*_uis` | World Bank variables use the Phase 7 units. The direct UNESCO R&D variables and their qualifiers remain separately sourced. |
| `*_publications`, `world_*_publications` | Eligible whole or fractional counts by definition. Each worldwide count is repeated across countries within a year. |
| `research_intensity`, `fractional_research_intensity` | Whole or fractional scientific publications per million residents. |
| `*_global_share_pct` | National output divided by worldwide output using the same count basis, expressed as a percentage. |
| `*_national_share_pct`, `*_world_share_pct` | AI share of science in the national or world corpus for the stated AI and count definitions, expressed as a percentage. |
| `*_relative_specialization` | National AI share divided by the worldwide share for the same definition. An index of 1 means the shares are equal. |
| `*_growth_pct`, `research_economic_growth_gap_pp` | Adjacent-year percentage growth. The gap subtracts derived real GDP per capita PPP growth from research intensity growth in percentage points. |
| `log_*`, `delta_log_*`, `*_lag1`, `*_lag2` | Natural logs, adjacent-year differences in natural logs, and values from one or two calendar years earlier. |
| `missing_*` | Boolean flags for missing original or scope-specific input data. The missingness table also counts blank source qualifiers, which may indicate no qualifier on an observed value. [Missingness table](../data/phase8/missing_data.csv). |
| `field_publications`, `world_field_publications`, `*_field_share_pct`, `relative_field_specialization` | Counts, shares and the ratio of the national share to the world share for each primary field. The unclassified bucket has counts and shares. |

The [quality manifest](../data/phase8/quality_manifest.json) records model-input coverage and output checksums. The archived 2025 inputs omit some national and economic series, field counts, fractional counts and the new July group. Missing extension values stay blank. [Source fingerprints](../data/phase8/source_checksums.json)

## Phase 9 result tables

The [findings report](phase9_findings.md) links the table for each research question. Compound annual growth uses nine intervals between 2015 and 2024. Growth and share changes in percentage points use the same publication and population definitions throughout.

| Outputs | Interpretation |
| --- | --- |
| [Annual output](../data/phase9/annual_country_output.csv), [endpoints](../data/phase9/country_endpoints.csv), [world output](../data/phase9/annual_world_output.csv), [regional income summaries](../data/phase9/region_income_summary.csv) | Annual national trends, country compound growth rates and medians by region and fixed FY2016 class. |
| [Annual divergence](../data/phase9/growth_divergence_annual.csv), [category totals](../data/phase9/growth_divergence_summary.csv) | Real GDP per capita and research-intensity growth, their difference in percentage points and direction categories at three thresholds. |
| [Estimates](../data/phase9/model_estimates.csv), [sample membership](../data/phase9/model_samples.csv), [country exclusions](../data/phase9/model_leave_one_country_out.csv) | Coefficients or regional contrasts, CR2 standard errors, Satterthwaite degrees of freedom, t-based 95% intervals and individually excluded-country estimates. `countries` counts included clusters. `clusters_with_cr2_weight` counts clusters with non-negligible relative projection weight for that contrast. |
| [Event windows](../data/phase9/income_event_windows.csv), [transition comparisons](../data/phase9/income_group_comparisons.csv), [annual trajectories](../data/phase9/income_group_annual.csv) | July events in a five-position window, descriptive comparisons of stable and transitioned countries, and trajectories indexed to 2015 for each comparison group. |
| [Field shares](../data/phase9/field_pooled_shares.csv), [regional field shares](../data/phase9/field_regional_shares.csv), [field ranks](../data/phase9/field_economic_rank_associations.csv), [AI shares](../data/phase9/ai_pooled_shares.csv), [AI ranks](../data/phase9/ai_economic_rank_associations.csv) | Field and AI measures for pooled 2015–2017 and 2022–2024. Field ranks compare GDP growth with the change in pooled field shares. AI ranks compare GDP growth with endpoint changes in national and relative AI shares. |

Model labels ending in `lag0`, `lag1` and `lag2` use contemporaneous GDP, the previous year, and two years earlier, respectively. Level models use natural logs. Change models use adjacent-year differences in natural logs. The retained GNI and GDP comparison models share identical observations within each model form. [Build manifest](../data/phase9/analysis_manifest.json)

## Phase 10 validation data

| File | Key | Interpretation |
| --- | --- | --- |
| [Country benchmark](../data/phase10/external_country_validation.csv) | `iso3`, `benchmark` | Matched start and end years, count and percentage gaps, growth-rate agreement, research-intensity CAGRs and database-specific global share changes. `preferred_whole_benchmark` identifies the comparison used in the main external table. |
| [Annual benchmark](../data/phase10/external_annual_validation.csv) | `iso3`, `benchmark`, `year` | Recorded counts, annual rates, indices relative to each start year, and divergence category based on the same economic series and population. |
| [Benchmark summary](../data/phase10/external_benchmark_summary.csv) | `benchmark_sample`, `region` | All-country or regional summary of matched endpoint and annual agreement and intensity. |
| [Divergence checks](../data/phase10/divergence_sensitivity.csv) | `sample`, `publication_outcome`, `economic_indicator`, `threshold_pp` | Available and missing rows, category counts and the primary comparison on matched rows. Rates are percent or percentage points as marked. |
| [Economic models](../data/phase10/statistical_sensitivity.csv) | `model` | Covariates, fixed effects, sample size and support, regression slopes, CR2 and alternate CR1 intervals. `independent_formula_estimate` applies to six main models. |
| [Model membership](../data/phase10/statistical_model_membership.csv), [influence](../data/phase10/statistical_influence.csv) | `model`, `iso2`, `year` | Inclusion and missing-data reasons. Influence covers the two contemporaneous full-sample main models. |
| [Income timing](../data/phase10/income_transition_sensitivity.csv) | `alignment`, `boundary_2015_excluded` | Counts of events, directions, reversal countries and group CAGR medians. The boundary filter is the coded analysis year. |
| [AI definitions](../data/phase10/ai_definition_sensitivity.csv), [field checks](../data/phase10/field_share_sensitivity.csv) | `iso2`, `definition`; `sample`, `field_id` | Endpoint AI measures by definition and pooled discipline-share sensitivities. |
| [Country coverage](../data/phase10/country_coverage_validation.csv), [annual audit](../data/phase10/coverage/coverage_annual.csv) | `iso2`; `iso2`, `year` | National changes in works by venue and affiliation coverage. `share_of_live_gain_pct` is the contribution of that category to net change and can be negative. Categories overlap. |
| [Venue panel](../data/phase10/coverage/venue_country_year.csv), [date sample](../data/phase10/coverage/index_date_sample_summary.csv) | `iso2`, `year`, `source_id`; `iso2`, `publication_year` | Counts for the restricted set of primary sources and date buckets for 100 sampled publications per country-year cohort. Late dates fall after the end of the following year. |

Blank CSV cells indicate missing or inapplicable observations. Valid zero values remain numeric. Percentages and percentage points use the 0–100 scale. Fields ending in `_cagr_pct` report compound annual rates over the endpoint interval. Count and intensity measures always retain the publication definition used at extraction.

The [handover table set](../outputs/tables/phase11/paper_tables.md) gives manuscript-ready views of these and earlier results. Each Markdown table names the source table, and its companion CSV retains full source precision.
