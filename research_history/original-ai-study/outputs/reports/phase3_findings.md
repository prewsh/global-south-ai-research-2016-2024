# Phase 3 findings

The main study covers 12 countries from 2016 through 2024. The findings below use the primary AI topic definition. They describe the countries in this sample. The analysis methods and denominators are documented in the [Phase 3 method](../../docs/phase3_analysis_method.md).

## RQ1 Publication growth

Annual AI output increased in all 12 countries between 2016 and 2024. In the African sample, Nigeria rose from 215 to 1,522 publications (27.7% CAGR), Kenya from 33 to 204 (25.6%), Egypt from 650 to 2,356 (17.5%), and South Africa from 306 to 984 (15.7%). The unweighted mean of country CAGRs was 21.6% across the four African countries, 20.8% across the five Asian countries, and 7.3% across the three Latin American countries. The worldwide benchmark increased from 129,195 primary AI publications in 2016 to 310,938 in 2024. [Country changes](../tables/phase3/country_changes.csv) · [Regional comparisons](../tables/phase3/regional_change_comparisons.csv) · [Annual metrics](../tables/phase3/annual_metrics.csv)

Bangladesh had the highest endpoint CAGR in the sample (29.0%). Indonesia added the most publications (12,319) across the endpoints. Malaysia had the highest per-capita intensity in 2024 (92.5 primary-AI publications per million residents). These measures answer different questions about speed, scale, and population-adjusted activity. [Country changes](../tables/phase3/country_changes.csv) · [Annual metrics](../tables/phase3/annual_metrics.csv)

## RQ2 Research specialization

AI accounted for a larger share of all eligible national research in ten of the twelve countries from 2016–2018 to 2022–2024. All four sampled African countries had an increase. Across those four countries, the unweighted mean national share rose from 1.33% to 2.24%. The global share also rose. Measured relative to the global share, Kenya moved from 0.30 to 0.37, Nigeria from 0.53 to 0.55, and South Africa from 0.59 to 0.60. Egypt moved from 0.96 to 0.76. All four recent indexes were below the worldwide benchmark of 1.00. [Country changes](../tables/phase3/country_changes.csv) · [Regional period summary](../tables/phase3/regional_period_summary.csv)

## RQ3 Collaboration

Across the four sampled African countries, the equal-country mean domestic share fell from 59.9% in 2016–2018 to 51.1% in 2022–2024. The South–South share increased from 14.3% to 18.2%, and the North–South share increased from 22.2% to 25.9%. The unknown share rose from 3.6% to 4.8% and remains in the denominator. Domestic shares also fell in the sampled Asian and Latin American groups, whose South–South and North–South shares both rose. [Regional period summary](../tables/phase3/regional_period_summary.csv)

In 2022–2024, the United States was the most frequently recorded foreign partner for Kenya, Nigeria and South Africa. Saudi Arabia was the most frequent for Egypt, with 1,664 primary AI work–country links that had a recorded Saudi affiliation. A work can contribute to more than one named partner count. [Foreign partner links](../tables/phase3/foreign_partner_links.csv)

## RQ4 Local first authorship

The average inclusive local-first share across the four African countries fell from 57.1% in 2016–2018 to 40.4% in 2022–2024. Each of the four had a lower share in the recent period. Each also had more local-first works in absolute terms as its base of confirmed international works with known first-author status grew. The corresponding country-average changes were −5.2 percentage points for the Asian sample and −6.6 for the Latin American sample. [Pooled metrics](../tables/phase3/pooled_period_metrics.csv) · [Regional comparisons](../tables/phase3/regional_change_comparisons.csv)

| Country | 2016–2018 local first | 2022–2024 local first |
| --- | ---: | ---: |
| Egypt | 472 / 801 (58.9%) | 1,378 / 3,089 (44.6%) |
| Kenya | 27 / 48 (56.3%) | 57 / 172 (33.1%) |
| Nigeria | 128 / 202 (63.4%) | 645 / 1,313 (49.1%) |
| South Africa | 185 / 372 (49.7%) | 396 / 1,140 (34.7%) |

The denominator is confirmed cross-border AI work with known inclusive first-author affiliation. Kenya's early denominator was 48, so a few works can materially shift its rate. The collaboration breakdown and exclusive local-first counts are available for later sensitivity analyses. [Pooled metrics](../tables/phase3/pooled_period_metrics.csv) · [Leadership by collaboration](../tables/phase3/leadership_by_collaboration.csv)

## Peer comparability

| African country | Closest same-income peer | Standardized distance |
| --- | --- | ---: |
| Egypt | Indonesia | 0.93 |
| Kenya | Vietnam | 0.86 |
| Nigeria | Pakistan | 0.65 |
| South Africa | Colombia | 0.21 |

These are the closest comparisons under the planned three-measure baseline screen. Egypt–Indonesia has the largest gap among the selected pairs, while South Africa–Colombia has the smallest. There was no same-income Latin American candidate for Egypt, Kenya, or Nigeria. South Africa's closest Asian candidate was Malaysia. Inclusive local-first shares fell more in each African country than in its closest same-income peer. The pairwise changes are descriptive. [Baseline profiles](../tables/phase3/baseline_profiles.csv) · [All peer distances](../tables/phase3/peer_distances.csv) · [Peer comparisons](../tables/phase3/peer_comparisons.csv)

## Exploratory statistical comparisons

The association between changes in national AI share and changes in local-first share was weak in this sample (Spearman ρ = −0.224, two-sided permutation reference probability 0.485, country bootstrap reference interval −0.804 to 0.473). The dispersion of log relative specialization fell from 0.583 to 0.447. Its paired-bootstrap interval for the change was −0.308 to 0.087, leaving uncertainty about convergence. Baseline values also enter the change formula. [Country-level correlations](../tables/phase3/country_level_correlations.csv) · [Specialization convergence](../tables/phase3/specialization_convergence.csv)

The mean local-first share change in the African sample was 11.0 percentage points lower than the mean change in the eight comparison countries. The income-stratified permutation reference probability was 0.006 using 175 possible allocations. The annual model, accounting for repeated observations by country, estimated a −1.58 percentage-point-per-year slope difference (country jackknife reference interval −2.68 to −0.47). For national AI share, the estimated annual slope difference was +0.08 percentage points (reference interval −0.10 to +0.26). The twelve countries are a selected sample with four African countries. These results describe associations and provide no basis for assigning effects to geography, income or policy. [Regional comparisons](../tables/phase3/regional_change_comparisons.csv) · [Annual country models](../tables/phase3/country_cluster_panel_models.csv)

## Work remaining

Phase 4 will test whether the conclusions hold under different AI definitions, document types, counting and affiliation rules, exclusion of influential countries, and inclusion of 2025. It will compare a stratified sample with publisher records and check comparable trends against CSET. The follow-up [Phase 4 report](phase4_robustness_validation.md) documents a compatible grouped denominator and the fractional specialization results. Phase 5 will use the validated results for figures, final tables and the paper-ready summary.
