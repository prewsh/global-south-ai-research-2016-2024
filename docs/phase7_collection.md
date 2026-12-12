# Phase 7 source collection and coverage

Completed on 12 December 2026. Source tables cover all 18 countries for 2012–2024, including the 2012–2014 baseline and 2015–2024 primary period. Publication tables also include worldwide counts. The 180 country-years for the main analysis will be merged and validated in Phase 8. The original 2025 files remain a separate sensitivity source with partial sample coverage. [Source data and manifests](../data/phase7/) · [Phase tracker](execution_plan.md)

## OpenAlex

| Output | Coverage and checks |
| --- | --- |
| [Whole publication counts](../data/phase7/openalex_annual_counts.csv) | 234 national rows and 13 world rows. Each row has eligible science, primary AI, strict AI, the OpenAlex article type alone and primary AI within that article type. |
| [Primary field counts](../data/phase7/openalex_field_counts.csv) | 6,669 rows across 26 fields and an explicit unclassified bucket. The fields partition the whole science corpus in every scope and year. |
| [Fractional counts](../data/phase7/openalex_fractional_counts.csv) | 247 rows with compatible AI and science weights. Country credit is 1 divided by the number of distinct recorded countries. Worldwide fractional comparisons use the work universe with at least one attributable country. |
| [Archive reconciliation](../data/phase7/openalex_archive_reconciliation.csv) | All 281 overlap checks matched exactly, including 173 whole science counts and 108 checks across AI and article variants. The variant overlap compared Kenya, Indonesia and the world. A total of 605 whole count cells retain verified archived values. |
| [Publisher exclusion ledger](../data/phase7/publisher_exclusion_ledger.csv) | Two confirmed abstracts still classified as articles by OpenAlex. Excluded from the 2017 South African and world science, articles and Computer Science field totals. Adjusted fractional science by 0.75 country credits and two world works. The AI numerators were unaffected. |

The field queries used `primary_topic.field.id:include_unknown`. A structurally absent field bucket is recorded as zero only after the positive groups reconcile to the count in the same response. The primary AI definition is any assigned topic in subfield 1702. Strict AI uses the primary topic in that subfield. The national fractional check reconciled both whole count series against 468 country-year distributions, reusing 198 and filling 270. [Grouping documentation](https://help.openalex.org/api/grouping/) · [Field query manifest](../data/phase7/openalex_field_queries.json) · [Annual and fractional query manifest](../data/phase7/openalex_aggregate_queries.json)

**Budget.** The initial check showed a $1 daily free limit, $0.6336 available and $0 prepaid. Phase 7 used 363 successful OpenAlex data requests and $0.0363 of free allowance, leaving $0.5973. This comprises eight pilot requests, 243 remaining field requests, and 112 remaining annual and fractional requests. The work-level pilot checked metadata for the two already identified publisher exclusions. The OpenAlex cache retained all successful responses. The aggregate replay reused the cache after correcting how the script parsed those two responses. Cash spending was **$0**. [Field manifest](../data/phase7/openalex_field_queries.json) · [Annual and fractional manifest](../data/phase7/openalex_aggregate_queries.json)

## Economic and income sources

The [World Bank indicator table](../data/phase7/world_bank_indicators.csv) has 234 source rows. The provider's nine series are from the 11 November 2026 release. The [historical income table](../data/phase7/income_source_history.csv) gives both January and July classifications for all 234 country-years from the workbook fingerprinted in Phase 6. Primary-period coverage is as follows. [External source manifest](../data/phase7/external_source_manifest.json)

| Indicator | Available of 180 |
| --- | ---: |
| Population, real GDP per capita PPP, Atlas GNI per capita, GDP per capita growth and total GDP growth | 180 each |
| Real GNI per capita | 153 |
| Internet use | 176 |
| R&D expenditure as share of GDP | 100 |
| Researchers per million | 88 |

The November 2026 UNESCO Institute for Statistics release provides three additional observations for each R&D measure where the World Bank extract has a blank. They are South Africa in 2023 and Indonesia and Thailand in 2024. Store the UNESCO values, observation qualifiers and original World Bank values side by side. Missing World Bank values remain blank. [Direct UNESCO data](https://databrowser.uis.unesco.org/resources/bulk) · [UIS comparison extract](../data/phase7/uis_research_inputs.csv)

## External publication benchmarks

- **NSF whole and author-fractional science counts** cover all 18 countries and the world in 2012–2023 in Tables SDISC-21 and SDISC-6. The 2026 release's Table S17 covers 11 of the selected countries and the world through 2024, with whole counts. Figure 29 supplies the worldwide series for 2014–2024. Keep vintages distinct. [NSF topical tables](https://ncses.nsf.gov/pubs/nsb20257/supplemental-tables) · [NSF 2026 downloads](https://ncses.nsf.gov/pubs/nsbsep20261/downloads)
- **World Bank scientific and technical journal articles** also cover the countries and world through 2023. Its published source is NSF/Scopus, so it is another release of the same measurement family. NSF's author-fractional method differs from OpenAlex's equal-country weighting. Use comparable trends and matched coverage in validation. [World Bank metadata](https://databank.worldbank.org/metadataglossary/environment-social-and-governance-%28esg%29-data/series/IP.JRN.ARTC.SC) · [Benchmark observations](../data/phase7/external_publication_benchmarks.csv)
- **CSET Country AI Activity Metrics** provides a complete flagged national AI series for all 18 countries in 2016–2024. Its classification differs from OpenAlex. The saved source supports an AI trend comparison across the common years. [CSET archive release](https://zenodo.org/records/22772306) · [AI benchmark observations](../data/phase7/cset_ai_benchmark.csv)

## Phase 8 handoff

Use the national whole counts, field counts, fractional alternatives, World Bank indicators and frozen income histories to build the 180-row primary analytical dataset. Keep the baseline separate and retain the official global benchmarks. Verify that the country-year keys, years and units agree before calculating growth, intensity and worldwide share. Record the availability of complete cases and the source of any supplemental research inputs. External-source comparisons are Phase 10 work. [Protocol](research_protocol.md) · [Data dictionary](data_dictionary.md) · [Research note](research_note.md)
