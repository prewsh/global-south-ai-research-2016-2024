# AI research growth, specialization, collaboration and leadership in the Global South

## Executive summary

In this 12-country sample, AI publication counts grew from 2016 to 2024 in every country. In Egypt, Kenya, Nigeria and South Africa, AI also became a bigger share of national research between 2016–2018 and 2022–2024. Each still had a smaller share than the worldwide benchmark in the recent period. Both South–South and North–South collaboration gained share on average across the four countries. The average share of confirmed international AI papers with a local first author fell from **57.1% to 40.4%**, even as each country recorded more such local-first papers. [Growth](../outputs/tables/final/02_publication_growth.csv) · [Specialization](../outputs/tables/final/03_ai_specialization.csv) · [Collaboration](../outputs/tables/final/04_collaboration.csv) · [Leadership](../outputs/tables/final/05_first_author_leadership.csv)

The leadership result depends on the definition. Nigeria's local-first share increased under the strict AI topic definition and when exclusively Nigerian first-author affiliations were required. The average decline across the four African countries held under both rules. The evidence supports a sample-specific finding that publication growth, national specialization and first-author representation can move in different directions. [Sensitivity results](../outputs/tables/final/07_robustness.csv) · [Country-by-scenario results](../outputs/tables/phase4/country_sensitivity.csv)

## Dataset and methods

The study covers Egypt, Kenya, Nigeria and South Africa in Africa, Bangladesh, Indonesia, Malaysia, Pakistan and Vietnam in Asia, and Brazil, Colombia and Mexico in Latin America. It uses OpenAlex research articles and full conference papers, country affiliations from authorship records, World Bank socioeconomic indicators and historical FY2016 income groups, and a frozen UNCTAD country classification. The main AI definition covers works with an assigned topic in the OpenAlex Artificial Intelligence subfield. Counts are pooled before calculating the rates for 2016–2018, 2019–2021 and 2022–2024. [Research protocol](research_protocol.md) · [Baseline profiles](../outputs/tables/final/01_baseline_and_peers.csv)

The broader 2016–2024 collection contained 264,298 unique records and 271,655 focal-country publication links before publisher verification. The final package excludes two verified conference abstracts in South Africa's 2017 expanded AI cohort and applies the correction to the affected national and worldwide scientific counts. This leaves **264,296 expanded-AI records**, **271,653 expanded country–publication links** and **179,655 primary-AI works**. The two exclusions do not affect the primary AI numerator. The 108 primary country-years and the separate 65,615-record 2025 extension are available in the [data completeness table](../outputs/tables/final/08_data_completeness.csv). [Eligibility correction](../outputs/tables/phase4/publisher_exclusion_impact.csv)

For the archived expanded 2016–2024 corpus, 17,428 works had at least one author without a recorded country and 6,839 lacked a recorded first-author country. The latter was about 2.6% of the archived works. Keep these coverage statistics with the corpus stage they describe. Leadership estimates use only confirmed cross-border coauthorships with a known first-author status under the stated rule, and the collaboration denominator retains an unknown category. [Data completeness](../outputs/tables/final/08_data_completeness.csv) · [Data quality report](../outputs/reports/phase2_data_quality.json) · [Data dictionary](data_dictionary.md)

## RQ1 Publication growth

AI publication counts rose in all 12 countries. Among the four African countries, Nigeria rose from 215 to 1,522 annual papers (27.7% compound annual growth), Kenya from 33 to 204 (25.6%), Egypt from 650 to 2,356 (17.5%), and South Africa from 306 to 984 (15.7%). In the full sample, Bangladesh recorded the fastest compound growth (29.0%). Indonesia added the most papers between the endpoints (12,319), and Malaysia had the highest AI research intensity in 2024 (92.5 publications per million residents). These metrics reflect rate of growth, absolute increase and output relative to population. [Table 2](../outputs/tables/final/02_publication_growth.csv) · [Figure 1](../outputs/figures/phase5/figure_01_ai_publication_growth.pdf)

## RQ2 Research specialization

Between 2016–2018 and 2022–2024, AI's share of eligible national research increased in 10 of the 12 countries, including all four African countries. Their equal-country average rose from 1.33% to 2.24%. The worldwide AI share also rose. On the relative specialization index, where 1.00 is the worldwide benchmark, Kenya rose from 0.30 to 0.37, Nigeria from 0.53 to 0.55, and South Africa from 0.59 to 0.60. Egypt fell from 0.96 to 0.76. Each recent-period value remained below 1.00. [Table 3](../outputs/tables/final/03_ai_specialization.csv) · [Regional summary](../outputs/tables/final/support_regional_period_summary.csv) · [Figure 2](../outputs/figures/phase5/figure_02_ai_specialization.pdf)

## RQ3 International collaboration

Across the four African countries, the equal-country mean domestic share fell from 59.9% to 51.1% between the early and recent periods. The South–South share rose from 14.3% to 18.2%, and the North–South share rose from 22.2% to 25.9%. The unknown share rose from 3.6% to 4.8%. Papers involving both developing and developed foreign partners enter North–South and carry a separate mixed-partner flag. [Table 4](../outputs/tables/final/04_collaboration.csv) · [Regional summary](../outputs/tables/final/support_regional_period_summary.csv) · [Figure 3](../outputs/figures/phase5/figure_03_collaboration_patterns.pdf)

In 2022–2024, the United States was the most frequently recorded foreign partner for Kenya, Nigeria and South Africa. Saudi Arabia was the leading recorded partner for Egypt, appearing on 1,664 primary AI publications linked to Egypt. A paper with several foreign countries contributes to each of its corresponding partner counts. [Partner counts](../outputs/tables/phase3/foreign_partner_links.csv) · [Figure 6](../outputs/figures/phase5/figure_06_foreign_partners.pdf)

## RQ4 First-author representation

The mean inclusive local-first share among the four African countries changed from 57.1% to 40.4%. The three-period series and the counts behind it are in Table 5. Each of the four countries had more local-first publications in the recent period. Its share of the larger eligible set declined under the main definition. [Table 5](../outputs/tables/final/05_first_author_leadership.csv) · [Regional summary](../outputs/tables/final/support_regional_period_summary.csv) · [Figure 4](../outputs/figures/phase5/figure_04_first_author_leadership.pdf)

| Country | 2016–2018 local-first works / eligible works | 2022–2024 local-first works / eligible works |
| --- | ---: | ---: |
| Egypt | 472 / 801 (58.9%) | 1,378 / 3,089 (44.6%) |
| Kenya | 27 / 48 (56.3%) | 57 / 172 (33.1%) |
| Nigeria | 128 / 202 (63.4%) | 645 / 1,313 (49.1%) |
| South Africa | 185 / 372 (49.7%) | 396 / 1,140 (34.7%) |

The breakdown by collaboration and first-author rule provides the eligible counts for every category. For example, the relatively small early base for Kenya makes its percentage sensitive to a few publications. First-author affiliation captures one form of institutional representation. [Table 5](../outputs/tables/final/05_first_author_leadership.csv) · [Leadership by collaboration](../outputs/tables/phase3/leadership_by_collaboration.csv)

## Economic comparison and statistical analysis

The closest same-income comparisons on baseline GDP per capita PPP, population and scientific output were Egypt–Indonesia, Kenya–Vietnam, Nigeria–Pakistan and South Africa–Colombia. South Africa–Colombia had the smallest standardized gap of these four pairs (0.21). Egypt–Indonesia had the largest (0.93). Egypt, Kenya and Nigeria had no same-income Latin American comparison in the sample. These peer comparisons describe similarities on the measured baseline characteristics. [Table 1](../outputs/tables/final/01_baseline_and_peers.csv) · [Peer comparisons](../outputs/tables/final/support_peer_comparisons.csv)

Across the 12 countries, the rank correlation between changes in national AI share and local-first share was −0.22, with a country bootstrap reference interval of −0.80 to 0.47. The observed spread of log relative specialization narrowed, with a change estimate of −0.14 and a paired bootstrap interval of −0.31 to 0.09. These comparisons leave uncertainty about the strength of the relationship and convergence. [Table 6](../outputs/tables/final/06_statistical_comparisons.csv) · [Figure 5](../outputs/figures/phase5/figure_05_specialization_and_leadership.pdf)

Compared with the eight sampled Asian and Latin American countries, the four African countries had a mean early-to-recent local-first share change that was 11.0 percentage points lower. The exploratory annual model estimated a slope difference of −1.58 percentage points per year, with a country-cluster jackknife reference interval of −2.68 to −0.47. The annual national AI share slope contrast was +0.08 points per year with an interval of −0.10 to +0.26. The sample is purposive and contains four African countries. The contrasts describe associations within the sample. [Table 6](../outputs/tables/final/06_statistical_comparisons.csv) · [Statistical method](phase3_analysis_method.md)

## Robustness and external validation

The increase in national AI share for all four African countries held up under whole counts, articles-only counts, alternate AI definitions and compatible fractional counts. The mean decline in local-first share persisted under fractional weights, complete affiliation cases, exclusion of 2024 and inclusion of 2025. Nigeria's local-first share increased by 3.34 points under strict AI and 4.84 points under exclusively local authorship. The mean across the four African countries remained negative under both definitions. [Table 7](../outputs/tables/final/07_robustness.csv) · [Country sensitivity results](../outputs/tables/phase4/country_sensitivity.csv) · [Fractional specialization](../outputs/tables/phase4/fractional_specialization.csv)

CSET/ETO also showed higher endpoint AI output in all 12 countries. Its national and partner counts differ in coverage, and it provides no first-author validation measure. The publisher audit checked one record per country. First-author countries were assessable for 10 records, with eight matching the stored values and two supplying missing affiliations. Two cases remained unresolved. The shared-DOI investigation identified the two conference abstracts excluded from the final reporting counts. [Robustness and validation report](../outputs/reports/phase4_robustness_validation.md) · [Publisher audit](../outputs/tables/phase4/publisher_audit_results.csv)

## Unexpected findings and implications

Growing publication counts and rising national AI shares coincided with a lower local-first share in confirmed international AI work for all four sampled African countries under the main rules. This suggests tracking publication volume, AI specialization and first-author representation as distinct indicators. The observed differences can inform questions about institutional research capacity and partnership structures. They do not identify the effects of funding, national policy or collaboration strategy. [Tables 2–6](phase5_output_index.md) · [Robustness checks](../outputs/reports/phase4_robustness_validation.md)

## Limitations and outstanding issues

The 12 countries are a purposive sample, and the baseline peer screen covers only three socioeconomic and research measures plus income group. OpenAlex topic coverage, affiliation gaps, authorship conventions and changing indexing can affect the results. The publisher audit is a small stratified diagnostic. The 2025 extension remains a sensitivity check due to recency and source coverage. The broader reproducibility archive keeps the original source snapshots and the large publication-level data locally. The public package includes the analytical country tables, counts, validation records and code required to reconstruct the analysis from those inputs. [Research protocol](research_protocol.md) · [Data quality report](../outputs/reports/phase2_data_quality.json) · [Execution report](../outputs/reports/final_research_execution.md)
