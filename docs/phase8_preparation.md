# Phase 8 analytical dataset and quality checks

Completed on 12 December 2026 using only the frozen sources. The primary dataset has **180 country-years** for 18 countries from 2015 through 2024. The 2012–2014 baseline and incomplete 2025 extension are separate. Phase 8 made zero API requests and spent **$0**. [Dataset and manifests](../data/phase8/) · [Research note](research_note.md)

## Outputs

| File | Rows | Contents |
| --- | ---: | --- |
| [Primary panel](../data/phase8/panel_2015_2024.csv) | 180 | One row per country and year, with science and AI counts, worldwide counts, economic indicators, income groups, growth, research intensity, specialization and economic lags. |
| [Baseline panel](../data/phase8/baseline_2012_2014.csv) | 54 | Observations available before the main period, with the same structure. |
| [2025 extension](../data/phase8/extension_2025.csv) | 18 | One row per country, including 11 with archived publication and population data and seven with missing source values. |
| [Primary field panel](../data/phase8/field_panel_2015_2024.csv) and [baseline field panel](../data/phase8/field_baseline_2012_2014.csv) | 4,860 and 1,458 | National and worldwide counts and shares for each of 26 named fields and an unclassified bucket. |
| [Income transitions](../data/phase8/income_transitions.csv) and [income trajectories](../data/phase8/income_trajectories.csv) | 15 and 54 | Events under two calendar alignments and classifications of every country over three comparison windows. |
| [Missingness table](../data/phase8/missing_data.csv) | 315 | Number present and missing for each column in each panel period. Empty source and derived values remain blank. |
| [Source fingerprints](../data/phase8/source_checksums.json) and [quality manifest](../data/phase8/quality_manifest.json) | | SHA-256 fingerprints for 14 inputs from the Phase 7 commit, build checks and output fingerprints. |

## Timing and counting checks

The July income history reproduces all **eight events** verified in Phase 6, including the two July 2015 boundary events. The January alignment places each of those changes in the following calendar year. It therefore has **seven events** in 2015–2024. Algeria's July 2024 upgrade is reflected in its January 2025 label. The event table retains the official effective date and GNI reference year under both alignments. The trajectory table distinguishes single moves, repeated moves and reversals, and provides a July window after the 2015 baseline boundary. [Transition ledger](../data/phase8/income_transitions.csv) · [Country trajectories](../data/phase8/income_trajectories.csv)

The builder verifies unique source and output keys, the complete country-year grid, scope of country and world counts, exact field totals, and the two publisher exclusions carried forward from Phase 7. For each field share, the denominator is eligible scientific output in the same country and year. Relative specialization is the national share divided by the corresponding worldwide share. The unclassified bucket retains its counts and shares for coverage checks. Fractional AI shares use fractional science totals for the same country or worldwide universe, and article-only shares use article-only science totals. [Data dictionary](data_dictionary.md) · [Phase 7 eligibility ledger](../data/phase7/publisher_exclusion_ledger.csv)

Publication growth and research-intensity growth in 2015 use the 2014 baseline. Annual real GDP per capita PPP growth uses the adjacent constant-price GDP series and is stored separately from published World Bank GDP-per-capita growth. Economic lags use exact prior calendar years, including 2014 and 2013 for the 2015 level lags. Growth and lags stay blank where their inputs are outside the observed series or missing. Research intensity and the current and lagged real GDP per capita PPP inputs have coverage for all 180 main-period rows. [Primary panel](../data/phase8/panel_2015_2024.csv) · [Quality manifest](../data/phase8/quality_manifest.json)

## Remaining coverage limits

| Main-period source measure | Observed of 180 |
| --- | ---: |
| Population, real GDP per capita PPP, Atlas GNI per capita, and both published GDP growth series | 180 each |
| Real GNI per capita | 153 |
| Internet use | 176 |
| World Bank R&D expenditure as a share of GDP | 100 |
| World Bank researchers per million | 88 |
| Direct UNESCO R&D expenditure and researchers | 103 and 91 |

UNESCO fields are kept alongside the World Bank series. The optional 2025 file carries the 11 available national publication and macroeconomic observations from the earlier extraction. It has no field or fractional counts and no frozen July 2025 income classification. Its January 2025 class is the known July 2024 classification carried into January by the published fiscal-year rule. Any 2025 sensitivity comparison must use the countries with matched observations. [Missingness table](../data/phase8/missing_data.csv) · [2025 extension](../data/phase8/extension_2025.csv)

## Reproduction and Phase 9 handoff

Run `make phase8` to rebuild all outputs from tracked sources. The source checksums make the date and version of each input explicit. Phase 9 will use the primary panel and field table to answer the five research questions, with the baseline, transition ledger and missingness table guiding the comparisons. [Phase 9 plan](execution_plan.md#phase-9-analysis-steps) · [Research protocol](research_protocol.md)
