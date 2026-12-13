# Phase 4 robustness and validation method

## Sensitivity comparisons

Use the frozen Phase 3 outcomes as the reference. Preserve the study period and the original source files.

| Check | Implementation |
| --- | --- |
| AI definitions | Repeat all eligible measures using strict AI (primary topic in AI) and expanded AI (AI or computer vision topic). |
| Publication types | Restrict the numerator and benchmark to articles. |
| Fractional counting | Weight each focal country–work link by 1 divided by the number of recorded countries. Weight both sides of collaboration and first-author rates in this variant. Compute fractional specialization separately with compatible grouped science denominators. |
| Affiliation coverage | Recompute collaboration and leadership among works with complete observed affiliation coverage. Keep this restricted comparison separate from national specialization. |
| First author | Compare inclusive and exclusively local rules. Assign unknown first authors on confirmed cross-border works to all-local and all-nonlocal extremes. For bounds on change, contrast opposite extremes between early and recent periods. The bounds are conditional on confirmed cross-border work. |
| Collaboration policy | Move international affiliation links without a confirmed cross-border pair of authors into unknown. Separately, recognize an observed developing foreign partner when the recorded partners lack a known developed country, even if other affiliations remain incomplete. |
| Time windows | Exclude 2024, compare 2023–2025 and 2022–2025 with the original early period, and test single-year endpoints. Annualize publication volume before comparing windows of different lengths. Use grouped counts for all specialization denominators. |
| Influential countries | Recompute Africa–comparison-group changes and the annual slope contrasts after removing each country. Recalculate the specialization and leadership correlation on the remaining countries. |

## Fractional specialization

Calculate the national numerator and denominator for each focal country and year from OpenAlex groups of the form `countries_distinct_count = k`. The focal country contributes `n/k` from a bucket containing `n` works. Filter the numerator to primary AI and retain eligible articles and conference papers in both queries. Worldwide, each country-attributable work contributes a total of one after summing its fractional contributions across all countries. Use worldwide primary-AI and total-science counts filtered to at least one recorded country. The resulting worldwide comparator pertains to country-attributable work. [OpenAlex work country count](https://help.openalex.org/data/works/attributes/) · [Archived fractional queries](../outputs/reports/phase4_fractional_query_manifest.json)

Check bucket totals against the archived national aggregates, and check the complete primary-AI bucket distribution against the frozen work–country corpus. Pool fractional counts before dividing. Apply the Phase 3 benchmark interpretation with the matching fractional denominators.

## Publisher audit

Select one DOI-bearing primary AI work per focal country. The fixed assignment covers all twelve combinations of the three publication periods and the four collaboration categories. Prefer a proceedings paper in four pre-assigned strata and a journal article in eight. Choose the eligible work with the smallest seeded MD5 ordering of its OpenAlex ID within the preferred type. If a preferred type has no eligible work, accept the other document type in the same stratum. Keep the selected record even when the publisher’s affiliation page is inaccessible.

Compare title, document type, year, first-author order, first-author country and the visible work-country set using accessible publisher pages, proceedings, or an identified copy of the original work. Label publisher-deposited metadata and indirect records separately. Record online-first years where relevant. Preserve unresolved fields and distinguish recovered affiliations from contradicted ones. The audit checks individual records; this design provides no corpus-wide error-rate estimate. The two OpenAlex items sharing a DOI were investigated separately. Apply any source-verified document exclusions as a labeled sensitivity adjustment to both the grouped AI count and scientific count where affected.

## CSET/ETO checks

Verify the checksums against the source manifest. Compare the CSET/ETO `All` AI national article series with the OpenAlex primary AI count on the countries and materially complete years shared by both sources. Compare endpoint directions and rank correlations of annual counts. Definitions, source coverage and publication-linking rules differ. [Country AI Activity Metrics](https://www.eto.tech/dataset-docs/country-ai-activity-metrics/index.html)

For bilateral comparisons, retain only CSET pair-years marked complete and actually reported. CSET suppresses counts below 25. Check agreement of mirrored source rows before deduplicating them. When a pair contains two focal countries, keep one observation from each focal country’s perspective. Compare rank ordering of the common pair-years and the largest recent partner on common support. Observed affiliation pairs are the most comparable OpenAlex measure. These datasets can corroborate count patterns and recurring partnerships. They do not contain byline-based local-first measures. [Cross-Border Tech Research Metrics](https://www.eto.tech/dataset-docs/cross-border-tech-research-metrics/index.html)
