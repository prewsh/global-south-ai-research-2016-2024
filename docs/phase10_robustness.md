# Phase 10 robustness and validation

The evidence supports recurring divergence between scientific publishing and economic growth, with Nigeria as a strong example. Estimated economic associations depend on the publication measure, model and available observations. The country results cover the 18 selected economies. [Updated findings by research question](validated_findings.md) · [External bibliometric report](phase10_external_validation.md) · [Coverage investigation](phase10_publication_coverage.md)

## Research–economic divergence

The primary rule compares annual changes in publications per million people and in constant-PPP GDP per capita. Growth within ±0.5% is treated as near zero. In the primary 180 country-years, both rose in 111, research rose as the economy shrank in 28, the reverse occurred in 17, both fell in four, and at least one was near zero in 20. The 2015 growth comparison uses 2014 data. The table reports the available country-years under each check and retains a matched primary comparison for each complete-case subset. [Divergence grid](../data/phase10/divergence_sensitivity.csv) · [Original annual data](../data/phase9/growth_divergence_annual.csv)

| Check | Opposite directions | Rate |
| --- | ---: | ---: |
| Primary whole-count publications per million | 45/180 | 25.0% |
| Raw counts, whole / fractional / article-only | 40 / 42 / 40 of 180 | 22.2% / 23.3% / 22.2% |
| Publications per million, fractional / article-only | 46 / 48 of 180 | 25.6% / 26.7% |
| World publication share, whole / fractional | 45 / 49 of 180 | 25.0% / 27.2% |
| Published WDI GDP-per-capita growth | 45/180 | 25.0% |
| Real GNI per capita / matched primary GDP measure | 42 / 38 of 149 | 28.2% / 25.5% |
| Aggregate real GDP growth | 41/180 | 22.8% |
| Primary rule with ±0% / ±1% thresholds | 57 / 38 of 180 | 31.7% / 21.1% |
| Exclude Indonesia / exclude Nigeria | 44 / 40 of 170 | 25.9% / 23.5% |
| Exclude 2020–2021 | 26/144 | 18.1% |
| 11 countries with complete 2025 data, through 2024 / through 2025 | 26/110 / 27/121 | 23.6% / 22.3% |
| Matched NSF years, OpenAlex / Scopus | 42 / 48 of 173 | 24.3% / 27.7% |

The same total can hide different country-years. For example, 14 of 180 rows changed divergence status when research intensity was replaced with whole world share, and 22 changed using fractional world share. Fractional share uses the fractional world denominator. The Scopus benchmark also supports Nigeria's decade-long divergence, with publications per million rising 12.70% annually as real GDP per capita fell 1.18% annually. [Complete divergence comparisons](../data/phase10/divergence_sensitivity.csv) · [Matched external evidence](../data/phase10/external_country_validation.csv)

## Models and uncertainty

We ran **70 specifications** and saved all estimates, 95% intervals and model membership. Levels use logarithms and country and year effects unless marked otherwise. The change models use annual log differences with year effects. Primary intervals use country-cluster CR2 with Satterthwaite degrees of freedom. Statsmodels reproduced all point estimates within an absolute tolerance of `1e-8`, and its independently constructed fixed-effects formulas reproduced the six primary level and change coefficients. We reproduced the Phase 9 CR2 intervals and degrees of freedom using the original estimator. The independently estimated Statsmodels CR1 intervals are an alternative, with cluster-based degrees of freedom, so they answer a separate uncertainty check. For the main GDP levels, CR1 gives [−0.08, 3.35] and CR2 gives [−0.45, 3.72]. The intervals may vary in small samples. [Model results](../data/phase10/statistical_sensitivity.csv) · [Membership](../data/phase10/statistical_model_membership.csv) · [Statsmodels clustered covariance](https://www.statsmodels.org/dev/generated/statsmodels.regression.linear_model.OLSResults.get_robustcov_results.html)

| Model | Country-years | Countries | Slope | CR2 95% interval |
| --- | ---: | ---: | ---: | ---: |
| GDP/person levels, main | 180 | 18 | 1.64 | −0.45 to 3.72 |
| GDP/person changes, main | 180 | 18 | 0.76 | −0.05 to 1.57 |
| GDP/person levels, one- / two-year lag | 180 each | 18 | 1.61 / 1.65 | −0.49 to 3.72 / −0.41 to 3.71 |
| GDP/person changes, one- / two-year lag | 180 each | 18 | 0.70 / 0.63 | −0.30 to 1.69 / −0.21 to 1.47 |
| GDP/person levels without Indonesia | 170 | 17 | 1.14 | −0.29 to 2.57 |
| GDP/person levels without Nigeria | 170 | 17 | 2.15 | −0.21 to 4.52 |
| GDP/person changes excluding pandemic outcome years | 144 | 18 | 1.17 | −0.25 to 2.58 |
| GDP/person changes excluding intervals touching pandemic years | 126 | 18 | 1.16 | −0.29 to 2.62 |
| Real GNI/person levels | 153 | 18 | 2.42 | 0.18 to 4.65 |
| GDP/person levels, same rows as GNI | 153 | 18 | 3.11 | 0.63 to 5.58 |
| Real GNI/person changes | 149 | 15 | 0.13 | −0.89 to 1.15 |
| GDP/person changes, same rows as GNI | 149 | 15 | 1.01 | −0.04 to 2.06 |
| Fractional research intensity, GDP/person changes | 180 | 18 | 0.86 | 0.08 to 1.64 |
| Article-only research intensity, GDP/person changes | 180 | 18 | 0.90 | 0.18 to 1.62 |
| Stable 2015 venue cohort, GDP/person changes | 162 | 18 | −0.16 | −1.48 to 1.17 |
| Whole research intensity, GDP/person changes, same 162 rows | 162 | 18 | 0.71 | −0.11 to 1.52 |
| GDP/person levels with country-specific linear trends | 180 | 18 | 0.28 | −0.42 to 0.99 |

Including only country effects gives 3.31 [1.29, 5.32]; adding year effects gives 1.64 [−0.45, 3.72], and adding country trends reduces the estimate further. Some positive results appear for current GDP changes with fractional or article-only outcomes, and for level models restricted to cases with available R&D or researcher data. Those selected samples contain 100 and 88 observations, respectively. These models use research inputs to define the sample; they do not estimate effects of research investment. Only 15 GNI clusters contributed to the CR2 contrast in levels. These checks were exploratory and the intervals are pointwise. [Full model results](../data/phase10/statistical_sensitivity.csv)

A one-year future GDP measure still had a positive level association with current publication intensity (1.60 [−0.39, 3.59], 162 observations). Swapping the outcome and predictor and using past research intensity also produced a positive association (0.085 [0.032, 0.138], 180 observations). Shared trends, persistence, coverage changes and omitted variables remain possible explanations. These timing exercises give no causal identification. The highest observation-level Cook's distances in the main levels model were Indonesia 2015 and Honduras 2015. In the changes model they were Honduras 2016 and 2015. Cook's distance is a model diagnostic; country omissions separately handle sensitivity to dropping entire clusters. [Influence results](../data/phase10/statistical_influence.csv) · [Original every-country omission results](../data/phase9/model_leave_one_country_out.csv)

## Income timing

Under the primary July schedule, there were eight events across five countries, with six upgrades and two downgrades. Kenya and Bangladesh entered the study's middle-income sample at the July 2015 boundary. Post-boundary events covered Algeria, Guatemala and Indonesia, with four upgrades, two downgrades and reversals in Algeria and Indonesia. The growth medians for transition and stable countries were 11.17% and 7.74%, respectively. After excluding the baseline events, the comparison was 11.17% and 9.95%. [Transition summaries](../data/phase10/income_transition_sensitivity.csv) · [Effective dates and directions](../data/phase8/income_transitions.csv)

The January check assigns each classification to the first January it was in force. It shifts the two boundary events to January 2016 and Algeria's latest upgrade outside the study in January 2025. Seven events across five countries remain, with five upgrades, two downgrades and one country with a reversal. The January filter is based on the analysis year, so it retains the 2015-effective boundary events once assigned to 2016. The original July, post-baseline comparison is the main boundary sensitivity. Switching the baseline income strata from FY2016 to FY2015 reclassifies Kenya and Bangladesh as low income. The selected Asian middle-income groups still have the highest within-group medians, with the different group membership shown. The number of later events, overlapping windows and unequal group sizes support descriptive comparisons only. [Transition summaries](../data/phase10/income_transition_sensitivity.csv) · [Income strata comparison](../data/phase10/baseline_income_sensitivity.csv) · [Original event windows](../data/phase9/income_event_windows.csv)

## Reproduction and cost

Run `make phase10` to replay the frozen public group counts and date histograms and regenerate all validation tables offline. The build checks the Phase 8 and Phase 9 inputs and records input and output checksums. Live collection is optional and can yield newer results. The 12 December collection used **$0 cash**. Published receipts record usage from the free allowance. [Validation manifest](../data/phase10/validation_manifest.json) · [Coverage allowance receipt](../data/phase10/coverage/coverage_budget.json) · [Index date receipt](../data/phase10/coverage/index_date_sample_manifest.json)
