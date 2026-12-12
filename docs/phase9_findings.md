# Phase 9 findings and evidence

**Scientific publishing expanded across the sample. Economic growth and research growth often moved together, and they diverged in 45 of 180 country-years under the main growth rule.** These are results for the 18 selected countries and the frozen OpenAlex corpus, covering 2015–2024. The analysis reports associations and descriptive comparisons. Phase 10 has since tested counting, coverage, income timing and external benchmarks. Use the updated findings for the current interpretation. [Validated findings](validated_findings.md) [Protocol](research_protocol.md) · [Analysis tables](../data/phase9/) · [Research note](research_note.md)

## RQ1 · How did scientific research output change?

All **18 countries** had more eligible papers, more papers per million residents, and a higher share of worldwide eligible publications in 2024 than in 2015. Across countries, the median annual compound growth rate was **12.00%** for publication counts and **10.15%** for research intensity. Worldwide annual output rose from **6.21 million to 7.03 million**, a 13.24% increase over the whole period. The growth rate for each country uses nine annual intervals. National counts assign a work to every recorded country, so countries' shares can overlap. [Annual country counts](../data/phase9/annual_country_output.csv) · [Country endpoints](../data/phase9/country_endpoints.csv) · [Annual world counts](../data/phase9/annual_world_output.csv)

Nigeria went from **15,594 to 57,013 papers a year**, with publication intensity growing 12.97% a year while real GDP per capita declined 1.18% a year over the same endpoints. Indonesia had the largest recorded gain, from **59,119 to 639,736 papers**. Its scale and model influence make coverage and source composition important Phase 10 checks. [Country endpoints](../data/phase9/country_endpoints.csv) · [Influence results](../data/phase9/model_leave_one_country_out.csv)

## RQ2 · How were economic conditions associated with research intensity?

| Annual pattern | Country-years out of 180 |
| --- | ---: |
| GDP per capita and research intensity both grew | 111 |
| GDP per capita fell while research intensity grew | 28 |
| GDP per capita grew while research intensity fell | 17 |
| GDP per capita and research intensity both fell | 4 |
| At least one measure was within ±0.5% of zero growth | 20 |

Real GDP per capita is measured at constant purchasing power. The median annual gap between research intensity growth and real GDP per capita growth was **+8.80 percentage points**. The number of country-years moving in opposite directions was **57** using a zero threshold and **38** using a ±1% threshold. These counts describe annual patterns among repeatedly observed countries. [Annual divergence](../data/phase9/growth_divergence_annual.csv) · [Counts by threshold](../data/phase9/growth_divergence_summary.csv)

The country-and-year fixed-effects model estimates a GDP per capita elasticity of **1.64**, with a **95% interval of −0.45 to 3.72**. A 1% difference in real GDP per capita within a country corresponds to an estimated 1.64% difference in publication intensity after subtracting common year and persistent country differences. The year-adjusted first-difference slope was **0.76**, with a **95% interval of −0.05 to 1.57**. The one- and two-year GDP lag intervals also include zero in both model families. All six GDP models use the same 180 observations. Leaving one country out moved the contemporaneous level estimate between 1.14 and 2.15 and the changes estimate between 0.51 and 0.91. [Model estimates](../data/phase9/model_estimates.csv) · [Model samples](../data/phase9/model_samples.csv) · [Leave-one-country-out estimates](../data/phase9/model_leave_one_country_out.csv)

The real GNI per capita level estimate was **2.42**, with a **95% interval of 0.18 to 4.65**. The model used **153 rows**, with 15 countries contributing within-country variation. GDP levels also had a positive association on those same rows. Real GNI changes had a much smaller estimate on **149 rows**, **0.13** with a **95% interval from −0.89 to 1.15**. The evidence for the income relationship depends on the time comparison and which rows have data. [Matched-sample estimates](../data/phase9/model_estimates.csv) · [Model samples](../data/phase9/model_samples.csv)

## RQ3 · How did trajectories differ around income transitions?

Five countries recorded **eight July classification changes**. Their median annual increase in publication intensity was **11.17%**, compared with **7.74%** across the 13 countries without a change. When the two July 2015 entry events are omitted from the transition definition, the three countries with later changes still have a median of **11.17%**, compared with **9.95%** across the other 15 countries. These groups use the same 2015 and 2024 outcome endpoints. [Comparison groups](../data/phase9/income_group_comparisons.csv) · [Annual trajectories](../data/phase9/income_group_annual.csv)

The eight event windows separate Kenya and Bangladesh's July 2015 moves and show Algeria and Indonesia's reversals. Publication intensity was above its prior-year value at all eight transition dates, including both downgrades. Windows overlap for Algeria and Indonesia, and three of the 40 event-year positions fall after 2024. These features limit any interpretation of a change around the date itself. [Event-window data](../data/phase9/income_event_windows.csv) · [Income history](../data/phase8/income_transitions.csv)

![Research intensity around the eight income-group transitions](../outputs/figures/phase9/income_transition_windows.png)

## RQ4 · How did the regions compare?

Median annual growth in research intensity was **14.73% in the six Asian countries**, **8.54% in the six African countries**, and **4.82% in the six Latin American countries**. The Asian median was highest in each fixed income group. With three countries in each region–income group, these are comparisons within the selected sample. [Region and income summary](../data/phase9/region_income_summary.csv)

The GDP–research relationship varies with the regression specification. For example, the estimated Asia–Africa slope difference was **1.82** in levels (95% interval **−2.36 to 6.01**) and **−0.08** in annual changes (95% interval **−1.81 to 1.64**). Both the Asia–Africa and Latin America–Africa contrasts have intervals spanning zero in both model forms. [Regional model estimates](../data/phase9/model_estimates.csv)

## RQ5 · How did scientific fields and AI specialization evolve?

Comparing pooled 2015–2017 with pooled 2022–2024, **social sciences** had the largest increase in mean national share across the sample, from **15.72% to 18.25%**. **Agricultural and biological sciences** had the largest decrease, from **11.34% to 8.62%**. These averages give each country the same weight. The underlying national and world denominators are pooled separately before calculating each share. [Pooled field counts and shares](../data/phase9/field_pooled_shares.csv) · [Field summaries](../data/phase9/field_regional_shares.csv)

From 2015 to 2024, AI's share of national research rose in **16 of 18 countries**. AI also rose worldwide, from **1.93% to 4.42%** of eligible output. Only **five countries** increased their AI specialization relative to that global benchmark. Bangladesh, Algeria and Malaysia had AI shares above the world benchmark in 2024. The country-level ranks of real GDP per capita growth and national AI share change showed little association (Spearman **−0.09** across 18 countries). [Country endpoints](../data/phase9/country_endpoints.csv) · [Worldwide AI shares](../data/phase9/annual_world_output.csv) · [AI rank associations](../data/phase9/ai_economic_rank_associations.csv) · [Field rank associations](../data/phase9/field_economic_rank_associations.csv)

## Methods and reproduction

- **Descriptives.** Growth rates use adjacent calendar years and the 2014 baseline for growth in 2015. The headline country and regional summaries use medians of individual country growth rates. Field period counts are pooled within the national and world universes first, followed by equal-country regional means. Field and AI rank comparisons are descriptive and carry no multiple-testing claims. The incomplete 2025 extension is outside the main estimates. [Phase 8 source panel](phase8_preparation.md)
- **Models.** Unweighted log-level OLS includes country and calendar-year indicators. Unweighted first-difference OLS uses the change in natural log intensity and year indicators. Regional models estimate separate GDP slopes, with region intercepts added in first differences. Area contrasts compare two slopes on the same pooled fit. The model code verifies full column rank and remaining predictor variation after the indicators. It fits each model after excluding each available country and records the resulting range. [Statistical results](../data/phase9/model_estimates.csv) · [Estimator](../src/phase9_models.py)
- **Uncertainty.** Use country-cluster CR2 with the identity working covariance, full indicator design and generalized inverse square root of each residual projection block. Per-contrast 95% t intervals use the Satterthwaite approximation. We verified the implementation against the published unweighted two-way fixed-effects `clubSandwich` example, matching both coefficients, standard errors and degrees of freedom to its displayed precision. [Pustejovsky and Tipton](https://www.tandfonline.com/doi/full/10.1080/07350015.2016.1247004) · [Published panel-data benchmark](https://jepusto.github.io/clubSandwich/articles/panel-data-CRVE.html)
- **Limitations.** These are 18 selected countries and a small number of clustered units. The within-region comparison has six countries per region. GNI has 27 missing current levels and 31 missing annual growth observations. Changes in indexing or journal coverage could affect publication trends. The denominators and baseline country groups follow the frozen protocol. [Phase 8 missingness](../data/phase8/missing_data.csv) · [Phase 10 validation steps](execution_plan.md#phase-10-validation-steps)

Run `make phase9` from the repository to verify the five Phase 8 input tables and rebuild the analysis outputs. This phase made **zero data API requests** and spent **$0**. [Build manifest](../data/phase9/analysis_manifest.json)
