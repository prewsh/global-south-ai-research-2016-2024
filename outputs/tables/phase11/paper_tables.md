# Tables for the paper

CSV files retain the precision of the source results. Display values are rounded.

## Table 1. Sample and 2012–2014 baseline

Population, GDP/person and publications are annual means. Intensity uses pooled population and publications. GDP/person is in constant 2021 international dollars. Income group uses FY2016.

[CSV](01_sample_baseline.csv) · [Source table](../../../data/phase6/baseline_profiles.csv)

| Country | Region | Income | Population (millions) | Real GDP/person | Papers | Papers/million |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Algeria | Africa | Upper-middle | 38.42 | 14,850 | 9,087 | 236.5 |
| Botswana | Africa | Upper-middle | 2.14 | 16,126 | 507 | 236.7 |
| Egypt | Africa | Lower-middle | 95.34 | 13,090 | 18,510 | 194.1 |
| Kenya | Africa | Lower-middle | 44.98 | 4,463 | 3,392 | 75.4 |
| Nigeria | Africa | Lower-middle | 181.05 | 8,577 | 12,468 | 68.9 |
| South Africa | Africa | Upper-middle | 54.69 | 14,629 | 20,945 | 383.0 |
| Bangladesh | Asia | Lower-middle | 156.52 | 4,828 | 6,697 | 42.8 |
| Indonesia | Asia | Lower-middle | 255.81 | 10,112 | 32,651 | 127.6 |
| Kazakhstan | Asia | Upper-middle | 17.56 | 30,015 | 1,665 | 94.8 |
| Malaysia | Asia | Upper-middle | 30.18 | 25,854 | 26,696 | 884.6 |
| Pakistan | Asia | Lower-middle | 211.00 | 4,406 | 11,129 | 52.7 |
| Thailand | Asia | Upper-middle | 69.83 | 18,148 | 16,335 | 233.9 |
| Bolivia | Latin America | Lower-middle | 10.68 | 10,356 | 522 | 48.9 |
| Brazil | Latin America | Upper-middle | 198.48 | 19,086 | 118,462 | 596.8 |
| Colombia | Latin America | Upper-middle | 46.14 | 15,891 | 17,003 | 368.5 |
| Guatemala | Latin America | Lower-middle | 15.39 | 10,326 | 275 | 17.9 |
| Honduras | Latin America | Lower-middle | 8.89 | 5,650 | 244 | 27.4 |
| Mexico | Latin America | Upper-middle | 118.32 | 20,925 | 27,125 | 229.3 |

## Table 2. Publication growth by country

Whole counted OpenAlex articles and conference papers. CAGRs cover nine annual intervals from 2015 to 2024. World-share changes refer to the OpenAlex universe.

[CSV](02_publication_growth.csv) · [Source table](../../../data/phase9/country_endpoints.csv)

| Country | Region | 2015 papers | 2024 papers | Paper CAGR (%) | Intensity CAGR (%) | GDP/person CAGR (%) | World share change (pp) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Algeria | Africa | 12,121 | 17,592 | 4.23 | 2.43 | 0.19 | +0.055 |
| Botswana | Africa | 566 | 1,204 | 8.75 | 7.13 | 1.39 | +0.008 |
| Egypt | Africa | 24,992 | 72,641 | 12.59 | 10.64 | 2.52 | +0.630 |
| Kenya | Africa | 4,390 | 12,358 | 12.19 | 9.95 | 2.49 | +0.105 |
| Nigeria | Africa | 15,594 | 57,013 | 15.49 | 12.97 | -1.18 | +0.560 |
| South Africa | Africa | 23,128 | 37,087 | 5.39 | 3.98 | -0.74 | +0.155 |
| Bangladesh | Asia | 8,352 | 26,255 | 13.57 | 12.50 | 5.25 | +0.239 |
| Indonesia | Asia | 59,119 | 639,736 | 30.29 | 29.15 | 3.21 | +8.145 |
| Kazakhstan | Asia | 3,256 | 17,946 | 20.88 | 19.15 | 1.71 | +0.203 |
| Malaysia | Asia | 30,702 | 68,384 | 9.31 | 7.74 | 2.34 | +0.478 |
| Pakistan | Asia | 14,526 | 65,847 | 18.29 | 16.39 | 1.90 | +0.702 |
| Thailand | Asia | 19,128 | 58,686 | 13.27 | 13.07 | 1.69 | +0.526 |
| Bolivia | Latin America | 761 | 2,080 | 11.82 | 10.34 | 0.18 | +0.017 |
| Brazil | Latin America | 147,138 | 234,347 | 5.31 | 4.73 | 0.76 | +0.963 |
| Colombia | Latin America | 20,482 | 29,135 | 3.99 | 2.63 | 1.05 | +0.084 |
| Guatemala | Latin America | 378 | 1,130 | 12.94 | 11.17 | 1.78 | +0.010 |
| Honduras | Latin America | 629 | 827 | 3.09 | 1.29 | 1.41 | +0.002 |
| Mexico | Latin America | 32,545 | 54,128 | 5.82 | 4.91 | 0.29 | +0.246 |

## Table 3. Divergence across publication and economic measures

Opposite directions require one annual measure above +0.5% and the other below −0.5%. At least one series is near zero when it falls within those bounds. Comparisons use available pairs. Intensity means publications per million residents.

[CSV](03_economic_divergence.csv) · [Source table](../../../data/phase10/divergence_sensitivity.csv)

| Sample | Publication measure | Economic measure | Country-years | Economy down, research up | Economy up, research down | Total divergent | Divergent (%) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 2015–2024 | whole intensity | Real GDP/person (PPP) | 180 | 28 | 17 | 45 | 25.0 |
| 2015–2024 | whole intensity | Published GDP/person growth | 180 | 28 | 17 | 45 | 25.0 |
| 2015–2024 | whole intensity | Real GNI/person | 149 | 28 | 14 | 42 | 28.2 |
| 2015–2024 | whole intensity | Aggregate real GDP | 180 | 20 | 21 | 41 | 22.8 |
| 2015–2024 | whole count | Real GDP/person (PPP) | 180 | 29 | 11 | 40 | 22.2 |
| 2015–2024 | fractional count | Real GDP/person (PPP) | 180 | 28 | 14 | 42 | 23.3 |
| 2015–2024 | fractional intensity | Real GDP/person (PPP) | 180 | 28 | 18 | 46 | 25.6 |
| 2015–2024 | article count | Real GDP/person (PPP) | 180 | 28 | 12 | 40 | 22.2 |
| 2015–2024 | article intensity | Real GDP/person (PPP) | 180 | 28 | 20 | 48 | 26.7 |
| 2015–2024 | global share | Real GDP/person (PPP) | 180 | 26 | 19 | 45 | 25.0 |
| 2015–2024 | fractional global share | Real GDP/person (PPP) | 180 | 20 | 29 | 49 | 27.2 |
| omit Indonesia | whole intensity | Real GDP/person (PPP) | 170 | 27 | 17 | 44 | 25.9 |
| omit Nigeria | whole intensity | Real GDP/person (PPP) | 170 | 24 | 16 | 40 | 23.5 |
| omit 2020 2021 | whole intensity | Real GDP/person (PPP) | 144 | 11 | 15 | 26 | 18.1 |
| matched 2025 countries 2015 2024 | whole intensity | Real GDP/person (PPP) | 110 | 17 | 9 | 26 | 23.6 |
| matched 2025 countries 2015 2025 | whole intensity | Real GDP/person (PPP) | 121 | 17 | 10 | 27 | 22.3 |

## Table 4. Economic associations and sensitivity models

OLS level models use country and year effects. First differences are adjacent changes in log values with year effects. The country-trend row adds country-specific linear trends. All intervals use country-cluster CR2 with Satterthwaite degrees of freedom. The full model table retains all 70 estimates.

[CSV](04_panel_models.csv) · [Source table](../../../data/phase10/statistical_sensitivity.csv)

| Specification | Country-years | Countries | Slope | CR2 SE | df | 95% lower | 95% upper |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GDP/person, levels | 180 | 18 | 1.635 | 0.820 | 5.21 | -0.447 | 3.718 |
| GDP/person, levels, lag 1 | 180 | 18 | 1.614 | 0.825 | 5.10 | -0.494 | 3.723 |
| GDP/person, levels, lag 2 | 180 | 18 | 1.650 | 0.815 | 5.29 | -0.412 | 3.713 |
| GDP/person, changes | 180 | 18 | 0.760 | 0.367 | 10.79 | -0.049 | 1.569 |
| GDP/person, changes, lag 1 | 180 | 18 | 0.695 | 0.454 | 11.00 | -0.304 | 1.694 |
| GDP/person, changes, lag 2 | 180 | 18 | 0.631 | 0.380 | 10.57 | -0.209 | 1.470 |
| Real GNI/person, levels | 153 | 18 | 2.416 | 0.995 | 9.40 | 0.179 | 4.652 |
| GDP/person, matched GNI levels | 153 | 18 | 3.105 | 1.074 | 8.04 | 0.630 | 5.581 |
| Real GNI/person, changes | 149 | 15 | 0.130 | 0.456 | 9.85 | -0.890 | 1.149 |
| GDP/person, matched GNI changes | 149 | 15 | 1.010 | 0.470 | 9.91 | -0.038 | 2.059 |
| Fractional counts, GDP changes | 180 | 18 | 0.860 | 0.355 | 10.79 | 0.077 | 1.642 |
| Articles only, GDP changes | 180 | 18 | 0.904 | 0.326 | 10.79 | 0.184 | 1.624 |
| Stable venues, GDP changes | 162 | 18 | -0.156 | 0.602 | 11.17 | -1.480 | 1.167 |
| Whole counts, matched stable venues | 162 | 18 | 0.708 | 0.370 | 11.17 | -0.106 | 1.521 |
| GDP/person, country trends | 180 | 18 | 0.284 | 0.327 | 12.59 | -0.424 | 0.992 |

## Table 5. Income transitions by timing rule

Growth medians compare the same 2015 and 2024 endpoints. January assigns a July classification to the following calendar year. Excluding analysis-year 2015 therefore retains the two July 2015 events in the January comparison.

[CSV](05_income_transitions.csv) · [Source table](../../../data/phase10/income_transition_sensitivity.csv)

| Alignment | Window | Transition countries | Events | Up | Down | Reversal countries | Transition CAGR (%) | Other CAGR (%) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| july | Full study period | 5 | 8 | 6 | 2 | 2 | 11.17 | 7.74 |
| july | Exclude analysis-year 2015 | 3 | 6 | 4 | 2 | 2 | 11.17 | 9.95 |
| january | Full study period | 5 | 7 | 5 | 2 | 1 | 11.17 | 7.74 |
| january | Exclude analysis-year 2015 | 5 | 7 | 5 | 2 | 1 | 11.17 | 7.74 |

## Table 6. Regional median research intensity growth

Each regional median uses six selected countries. The preferred benchmark ends in 2023 or 2024 by country. Each OpenAlex comparison uses its matching endpoint.

[CSV](06_regional_benchmark.csv) · [Source table](../../../data/phase10/external_benchmark_summary.csv)

| Comparison | Region | Countries | OpenAlex CAGR (%) | Scopus CAGR (%) |
| --- | --- | ---: | ---: | ---: |
| Preferred matched whole | Africa | 6 | 8.62 | 8.68 |
| Preferred matched whole | Asia | 6 | 14.73 | 13.83 |
| Preferred matched whole | Latin America | 6 | 4.82 | 5.59 |
| 2015–2023 whole | Africa | 6 | 8.62 | 9.12 |
| 2015–2023 whole | Asia | 6 | 14.62 | 14.26 |
| 2015–2023 whole | Latin America | 6 | 4.35 | 5.59 |
| 2015–2023 fractional | Africa | 6 | 7.82 | 8.66 |
| 2015–2023 fractional | Asia | 6 | 14.22 | 13.36 |
| 2015–2023 fractional | Latin America | 6 | 4.20 | 4.69 |

## Table 7. AI share and specialization sensitivity

An increase compares 2024 with 2015. Relative specialization divides the national AI share by the worldwide AI share under the same AI definition and counting basis.

[CSV](07_ai_specialization.csv) · [Source table](../../../data/phase10/ai_definition_summary.csv)

| Definition | Countries | Higher national share | Higher relative specialization | Above world in 2024 |
| --- | ---: | ---: | ---: | ---: |
| Primary AI, whole counts | 18 | 16 | 5 | 3 |
| Strict AI, whole counts | 18 | 17 | 6 | 3 |
| Primary AI, articles only | 18 | 17 | 7 | 4 |
| Primary AI, fractional counts | 18 | 16 | 7 | 2 |

## Table S1. External validation by country

Matched whole counts start in 2015. The preferred 2024 Scopus release covers 11 countries. Earlier Scopus figures supply the other seven through 2023. Gaps are OpenAlex minus Scopus.

[CSV](S1_external_country_comparison.csv) · [Source table](../../../data/phase10/external_country_validation.csv)

| Country | End year | OpenAlex 2015 | OpenAlex end | Scopus 2015 | Scopus end | OpenAlex rise (%) | Scopus rise (%) | Gap (pp) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Algeria | 2023 | 12,121 | 14,236 | 5,128 | 10,027 | 17.4 | 95.5 | -78.1 |
| Botswana | 2023 | 566 | 1,109 | 315 | 863 | 95.9 | 174.0 | -78.0 |
| Egypt | 2024 | 24,992 | 72,641 | 14,403 | 38,697 | 190.7 | 168.7 | +22.0 |
| Kenya | 2023 | 4,390 | 11,115 | 2,178 | 4,626 | 153.2 | 112.4 | +40.8 |
| Nigeria | 2024 | 15,594 | 57,013 | 4,587 | 16,414 | 265.6 | 257.8 | +7.8 |
| South Africa | 2024 | 23,128 | 37,087 | 16,221 | 27,383 | 60.4 | 68.8 | -8.5 |
| Bangladesh | 2024 | 8,352 | 26,255 | 3,245 | 14,925 | 214.4 | 359.9 | -145.6 |
| Indonesia | 2024 | 59,119 | 639,736 | 5,749 | 50,743 | 982.1 | 782.6 | +199.5 |
| Kazakhstan | 2023 | 3,256 | 15,447 | 1,619 | 5,571 | 374.4 | 244.1 | +130.3 |
| Malaysia | 2024 | 30,702 | 68,384 | 21,776 | 40,327 | 122.7 | 85.2 | +37.5 |
| Pakistan | 2024 | 14,526 | 65,847 | 10,680 | 36,083 | 353.3 | 237.9 | +115.4 |
| Thailand | 2024 | 19,128 | 58,686 | 11,226 | 26,408 | 206.8 | 135.2 | +71.6 |
| Bolivia | 2023 | 761 | 1,578 | 289 | 501 | 107.4 | 73.4 | +34.0 |
| Brazil | 2024 | 147,138 | 234,347 | 59,460 | 76,374 | 59.3 | 28.4 | +30.8 |
| Colombia | 2024 | 20,482 | 29,135 | 7,527 | 14,542 | 42.2 | 93.2 | -51.0 |
| Guatemala | 2023 | 378 | 1,145 | 237 | 412 | 202.9 | 73.8 | +129.1 |
| Honduras | 2023 | 629 | 794 | 96 | 365 | 26.2 | 280.2 | -254.0 |
| Mexico | 2024 | 32,545 | 54,128 | 18,197 | 27,283 | 66.3 | 49.9 | +16.4 |
