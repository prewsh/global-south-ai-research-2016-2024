# Research note

This is the single dated record of research activity, decisions and evidence for the team writing the paper. Use the [protocol](research_protocol.md) for the study design and this note for what was actually done.

## 12 December 2026

### Scope and project setup

- Set up a private GitHub repository and an independent local checkout. The repository contains a Python environment setup, source scripts, tests and a standard place for data and results.
- Fixed the 12-country sample and the 2016–2024 study window. Recorded the four research questions and the planned analysis and validation rules in the protocol.
- Cash spending to date is **$0**. The local `.env` file is ignored by Git. OpenAlex requests that depend on a key stop before the daily free allowance is exhausted. The planned reserve is $0.01 of usage.

### OpenAlex scoping and preliminary counts

- Confirmed that the live API recognizes Artificial Intelligence (1702) and Computer Vision and Pattern Recognition (1707). The live filter accepts `article` and `conference-paper`. The 100-record anonymous pilot used the 2024 partition and returned the requested work fields and a continuation cursor. The API rejected `authors_count` in the initial compatibility check, so the validated field set omits it. [OpenAlex work types](https://help.openalex.org/data/work-types/) · [Cursor paging](https://help.openalex.org/api/paging/)
- The expanded 12-country union contained **264,298 unique eligible works** at the time of the grouped query. This is a query count. The page estimate is 2,647 list pages plus up to nine terminal requests, with about $0.2656 of nominal OpenAlex usage before retries. At the pilot speed and planned pacing, collection would take roughly 2½ hours of active time and about 222 MB for the compressed response cache. The account allowance and authenticated network speed still need verification. [Scoping report](../outputs/reports/openalex_scout.json) · [OpenAlex usage prices](https://help.openalex.org/access/example-costs/)
- Saved provisional annual total-science and primary-AI publication counts for all **108 country-years**, nine worldwide benchmark years and 12 baseline research-output averages for 2013–2015. The query manifest records exact filters, counts and retrieval times. These are aggregate inputs for growth and specialization. Use the authenticated run and reconciliation before drawing conclusions. [Country-year counts](../data/processed/scout_publication_counts.csv) · [Worldwide counts](../data/processed/scout_publication_counts_world.csv) · [Baseline averages](../data/processed/scout_baseline_research_output.csv) · [Query manifest](../outputs/reports/openalex_scout_counts.json)
- A keyless call to the live `/rate-limit` endpoint returned HTTP 401. The authenticated allowance check, second-page continuation and full work-level download remain pending. The collector has local tests for refusing prepaid accounts, preserving the allowance reserve, checking grouped totals and resuming from a saved cursor. [OpenAlex authentication and limits](https://help.openalex.org/api/authentication/)

### World Bank and validation sources

- Extracted all 12 FY2016 income groups from the World Bank's historical workbook. Seven were lower-middle-income and five were upper-middle-income. Added 2013–2015 mean population and constant PPP GDP per capita to the country configuration. Peer assignments remain open until the baseline publication counts are confirmed and comparability distances are calculated. [Country configuration](../config/countries.csv) · [World Bank historical classification](https://datahelpdesk.worldbank.org/knowledgebase/articles/906519-world-bank-country-and-lending-groups)
- Saved 144 World Bank country-year rows (12 countries over 2013–2024). All rows have population, PPP GDP and PPP GDP per capita. R&D expenditure is available in 81 rows, researcher density in 68, and internet use in 141. Source gaps are blank. The JSON endpoint returned HTTP 502 from this workspace, so collection used the World Bank's official per-indicator ZIP downloads. The six ZIPs identify their update as 11 November 2026. [Indicator panel](../data/processed/worldbank_indicators.csv) · [World Development Indicators](https://datatopics.worldbank.org/world-development-indicators/)
- Saved the UNCTAD group export and prepared a fixed development-status crosswalk. The source was retrieved on 12 December 2026. All 12 study countries map to developing economies. Sixteen of the 264 source entries in these two UNCTAD groups could not be joined automatically to an ISO2 code, so the crosswalk retains their original codes and names for review. [Crosswalk](../data/validation/unctad_development_status.csv) · [UNCTAD classifications](https://unctadstat.unctad.org/EN/Classifications.html)
- Downloaded and verified CSET/ETO Country AI Activity Metrics 1.12.0 and Cross-Border Tech Research Metrics 1.15.0. Use them to compare national AI publication trends and reported country pairs after confirming comparable coverage and definitions. The local archive checksums and exact versions are recorded. [Source manifest](../data/validation/source_manifest.json) · [Country AI Activity Metrics release](https://zenodo.org/records/22772306) · [Cross-Border Tech Research Metrics release](https://zenodo.org/records/24762756)
- Checked the free quarterly OpenAlex snapshot as a fallback. The local disk had roughly 25 GB free, while OpenAlex describes the compressed works JSON Lines snapshot as roughly 615 GB. A full local mirror is infeasible on this machine with the measured free space. Consider streaming or partitioning if the API allowance becomes a real blocker. [OpenAlex snapshot and sizes](https://help.openalex.org/access/snapshot/)

### Authenticated preflight and collection start

- At 11:21 WAT, the supplied local OpenAlex key authenticated successfully. The live account limit was $1.00 per day, with $1.00 available at the start and a $0.00 prepaid balance. The 2016 and 2024 pilots returned 100 works each. The 12-country count remained 264,298 works. The projected 2,656 list requests would use up to $0.2656 of the free allowance, with an estimated 215 minutes of active collection and about 191 MB of compressed response cache. The pilots used $0.0003 of the daily allowance. Cash spent is $0. [Authenticated preflight](../outputs/reports/openalex_preflight.json)
- Started work-level collection at 11:22 WAT. The collector fetches one year at a time, saves each page and cursor locally, and checks each year's distinct work count against the preflight. The first checkpoint confirmed that the collector could continue past the first page.

### Pagination correction

- The first pass stopped after 3,900 distinct works from 2016 when a date-sorted OpenAlex page repeated a work ID with the same publication date. The raw pages and checkpoint from that pass are preserved locally for diagnosis, excluded from the active collection, and retained outside Git.
- The live API accepts `sort=openalex:asc`, which orders by unique OpenAlex ID. Both authenticated 100-work pilots passed with the new order. The collector now checks that IDs strictly increase within and across pages. It also reuses the network connection while still checking the current free allowance before every uncached data request.
- Restarted the 2016 partition with the validated order at 11:25 WAT. The revised pilot estimated 75 minutes of active collection. OpenAlex showed $0.9954 of free allowance remaining after the new preflight. The count stayed at 264,298. Cash spent remained $0. [Updated preflight](../outputs/reports/openalex_preflight.json)

### Verified download progress

- **11:29 WAT.** Verified the 2016 partition against the grouped count: 14,872 distinct works across 149 list pages. OpenAlex initially truncated one authorship list, and the collector retrieved the full list using the free single-work endpoint. At the progress check, $0.9796 of free daily allowance remained and cash spent was $0. [Extraction manifest](../outputs/reports/extraction_manifest.json)
- **11:34 WAT.** Checked 2017 against the grouped count: 17,696 distinct works across 177 list pages. Complete authorship lists retrieved for 1 initially truncated records.
- **11:39 WAT.** Checked 2018 against the grouped count: 21,979 distinct works across 220 list pages. Complete authorship lists retrieved for 1 initially truncated records.
- **11:46 WAT.** Checked 2019 against the grouped count: 25,514 distinct works across 256 list pages. Complete authorship lists retrieved for 1 initially truncated records.
- **11:55 WAT.** Checked 2020 against the grouped count: 27,877 distinct works across 279 list pages. Complete authorship lists retrieved for 2 initially truncated records.
- **12:03 WAT.** Checked 2021 against the grouped count: 31,632 distinct works across 317 list pages. Complete authorship lists retrieved for 2 initially truncated records.
- **12:15 WAT.** Checked 2022 against the grouped count: 33,303 distinct works across 334 list pages. Complete authorship lists retrieved for 3 initially truncated records.
- **12:27 WAT.** Checked 2023 against the grouped count: 40,842 distinct works across 409 list pages. Complete authorship lists retrieved for 3 initially truncated records.
- **12:43 WAT.** Checked 2024 against the grouped count: 50,583 distinct works across 506 list pages. Complete authorship lists retrieved for 11 initially truncated records.

### Download complete

- **12:43 WAT.** Completed the expanded OpenAlex collection for all 12 countries and all nine years from 2016 through 2024. The nine local compressed JSONL files contain 264,298 works from 2,647 list pages. Each file matched its expected row count and stored checksum. The work IDs were unique across years. Full authorship lists were recovered for 25 works that OpenAlex initially truncated. [Completed extraction manifest](../outputs/reports/extraction_manifest.json)
- The final account check showed $0.2691 used from the free daily allowance, $0.7309 still available and a $0.00 prepaid balance. Total cash spent was $0.00.
- The local files are named `works_2016.jsonl.gz` through `works_2024.jsonl.gz` in `data/raw/openalex/`. The repository tracks the collection code, source provenance, and manifest.

### Phase 1 supplementary collection

- Reviewed the protocol, repository, notes and completed extraction manifest. Confirmed that all nine 2016–2024 corpus files were present and that the completed manifest recorded 264,298 works. Preserved the existing corpus and did not request those work records again.
- Audited all 38 original grouped OpenAlex responses against their filters, counts, retrieval timestamps and saved tables. Reused the 108 national and nine worldwide annual counts from those official API responses. Rebuilt the 36 annual national scientific counts for 2013–2015 and checked the 12 baseline averages. Archived the original annual buckets in Git so a collaborator can repeat the audit without the local cache or another API request. [Query manifest](../outputs/reports/openalex_scout_counts.json) · [Baseline annual counts](../data/processed/baseline_publication_counts.csv)
- Checked the SHA-256 values of the existing World Bank, UNCTAD and CSET files against the source manifest. Verified the FY2016 income classification for all 12 countries from the cached World Bank workbook. UNCTAD's dated extract includes all 12 focal countries in the developing group and retains 16 source entries without an automatic ISO2 match for later review. [Source manifest](../data/validation/source_manifest.json) · [UNCTAD crosswalk](../data/validation/unctad_development_status.csv)
- Extracted 12 separate World Bank rows for 2025 from the existing six archives, with no new downloads. Population and both PPP GDP measures are present for all 12 countries. The source has no 2025 values for R&D expenditure, researcher density or internet use in the focal sample. Those cells are blank. The original 144 rows for 2013–2024 remain unchanged. [2025 World Bank indicators](../data/processed/worldbank_indicators_2025.csv)
- At 13:23 WAT, the authenticated 2025 pilot returned 100 of 65,615 eligible expanded-AI publications. The list-request estimate was $0.0658 of free usage, against $0.7307 remaining after the pilot and a $0.00 prepaid balance. Started a separate 2025 download using the existing uniquely sorted cursor and per-request free-allowance guard. [2025 preflight](../outputs/reports/openalex_preflight_2025.json)

### Phase 1 complete

- At 13:42 WAT, the collection finished with 65,615 distinct 2025 works across 657 list pages. The compressed local file contains the expected number of rows and matches its checksum. The 2025 IDs had zero overlaps with the 2016–2024 corpus. The collector recovered complete authorship lists for 15 works whose initial records were truncated. [2025 extraction manifest](../outputs/reports/extraction_manifest_2025.json)
- Completed 78 additional grouped queries. They supply the national and worldwide 2025 total and AI counts, plus strict AI, expanded AI and article-only counts for the primary and sensitivity periods. All count subsets passed the consistency checks. The original 2016–2024 primary and worldwide query results and the 2013–2015 baseline results were reused from the cache. [2025 count table](../data/processed/publication_counts_2025.csv) · [Primary sensitivity count inputs](../data/processed/publication_sensitivity_counts.csv) · [Supplementary count manifest](../outputs/reports/openalex_supplementary_counts.json)
- Phase 1 used $0.0736 of free OpenAlex allowance. The final check showed $0.6573 of free allowance remaining and a zero prepaid balance. Cash spent was $0.

### Phase 2 approval gate

1. Validate eligibility and the three AI definitions, then write structured publication and authorship Parquet files. Keep 2025 in its own extension.
2. Apply the collaboration and local first-author definitions, calculate fractional credit using all recorded affiliation countries, and flag ambiguous or missing affiliations.
3. Reconcile publication and country-year counts against the source aggregates. Produce the 108-row primary analytical dataset, the 12-row 2025 extension and a detailed data quality report.

Later analysis will assess peer comparability, validate source records against original metadata, and answer the four research questions. Fractional specialization requires a compatible fractional scientific-output denominator.

## Phase 2 data preparation

- Made the GitHub repository public at the project owner's request after checking the Git history for the local credential, recognizable secret patterns, raw data paths and large tracked files. Confirmed that GitHub reported public visibility and that the branch could be read without GitHub credentials.
- Processed 264,298 publications, 984,150 authorship rows and 271,655 work–country links in the 2016–2024 corpus. Processed 65,615 publications and 262,877 authorship rows separately for 2025. All ten source exports matched their archived checksums. No work was excluded and no OpenAlex work ID appeared twice. The exported works omit the record-level retraction field, so retraction eligibility relies on the recorded non-retracted API filter.
- Built 108 primary and 12 extension country-year rows. All 480 comparisons agreed with the saved OpenAlex country-year aggregates for the primary, strict, expanded and primary article-only definitions. This comparison checks the focal-country AI corpus. The annual scientific denominators and worldwide counts are the saved grouped counts. [Primary panel](../data/processed/country_year_2016_2024.csv) · [2025 panel](../data/processed/country_year_2025.csv) · [Count reconciliation](../outputs/tables/phase2_count_reconciliation.csv)
- In the 2016–2024 expanded corpus, 17,428 works have at least one byline author without a recorded country and 6,839 have an unresolved first-author country. In the 2025 extension, these counts are 5,831 and 2,422. The preparation preserves these fields and nullable leadership status. The frozen UNCTAD crosswalk leaves `XK` unmapped, which affects 10 primary-period works and one extension work. [Data quality report](../outputs/reports/phase2_data_quality.json)
- One normalized DOI maps to two distinct OpenAlex work IDs. Their recorded titles differ. Both IDs remain in the corpus, and the candidate pair is saved in the local DOI audit for publisher-level validation. All 40 initially truncated lists were expanded during collection and are marked in the prepared data.
- Kept confirmed cross-border co-authorship distinct from affiliation-based collaboration and used all recorded countries in fractional weights. Phase 2 made no OpenAlex data requests and spent $0. No estimates or hypothesis tests were run.

### Phase 3 approval gate

1. Calculate the four sets of research metrics using the prepared counts and documented denominators, including annual trends and pooled three-year periods.
2. Assess baseline comparability with the three baseline measures, compare the African countries with economic peers, and report cases with weak comparability.
3. Run the planned exploratory associations, convergence analysis and repeated-country comparisons. Save the statistics and reproducible scripts and report evidential limits before the Phase 4 gate.

## Phase 3 main analysis

- Analyzed the 108 verified primary-period country-years and used the local work–country data for partner links and first authorship by collaboration type. Preserved 2025 for sensitivity analysis. Phase 3 made no OpenAlex data requests and spent $0. [Run manifest](../outputs/reports/phase3_run_manifest.json) · [Methods](phase3_analysis_method.md)
- All 12 sampled countries increased their annual primary AI publication counts from 2016 to 2024. AI's share of national research increased between the early and recent pooled periods in all four sampled African countries. Their 2022–2024 relative specialization indexes were each below the global benchmark. [Country changes](../outputs/tables/phase3/country_changes.csv)
- For the four African countries, the equal-country mean domestic share fell from 59.9% to 51.1% between pooled 2016–2018 and 2022–2024. The South–South and North–South shares increased. Mean inclusive local-first share among confirmed cross-border works with known first-author affiliation fell from 57.1% to 40.4%. All four countries had both a lower local-first share and more local-first publications in absolute terms. [Pooled metrics](../outputs/tables/phase3/pooled_period_metrics.csv) · [Regional summary](../outputs/tables/phase3/regional_period_summary.csv)
- Used FY2016 income groups and standardized log baseline population, PPP GDP per capita and scientific output for peer comparisons. The nearest same-income matches were Egypt–Indonesia, Kenya–Vietnam, Nigeria–Pakistan and South Africa–Colombia. Three African countries had no same-income Latin American candidate. [Peer comparisons](../outputs/tables/phase3/peer_comparisons.csv)
- Saved exploratory country-level Spearman associations, convergence estimates, income-stratified reference comparisons, and annual models accounting for repeated observations within countries. The small, purposive country sample limits inference. Results are associations within the sample. The main findings and their table references are in the preliminary report. [Phase 3 findings](../outputs/reports/phase3_findings.md)

### Phase 4 approval gate

1. Run the pre-specified sensitivity comparisons using alternate AI definitions, fractional AI output, article-only counts, alternate collaboration and leadership rules, 2025, and country-exclusion checks. Use whole-count specialization where the available scientific denominator is whole-count.
2. Validate a stratified set of publication records against publisher or proceedings metadata and compare common measures with CSET where scope aligns.
3. Record which Phase 3 findings survive those checks and which should be qualified before preparing the final research outputs.

## Phase 4 robustness and validation

- Ran 15 country-level definitions or time-window scenarios and 12 leave-one-country-out checks. The average domestic share decline and lower inclusive local-first share across the four African countries held across the relevant variants. Nigeria's local-first share increased under strict AI and exclusively local rules, qualifying the claim that each country declined. Worst-case bounds for unknown first-author affiliations remained negative in all four countries among confirmed cross-border works. [Robustness and validation report](../outputs/reports/phase4_robustness_validation.md)
- Established a matching fractional science denominator from grouped counts of distinct author countries. The primary AI histograms matched the frozen corpus for all 108 country-years. Under fractional counting all four African countries still devoted a larger national share to AI, and their recent relative indexes remained below 1.00. The 2016–2024 and 2025 raw publications were reused. Phase 4 used $0.0219 of free allowance for grouped requests and spent $0 in cash. [Fractional results](../outputs/tables/phase4/fractional_specialization.csv) · [Query manifest](../outputs/reports/phase4_fractional_query_manifest.json)
- Manually checked one publication per focal country across three periods and four collaboration categories. Verified first-author countries for 10 works, including two that OpenAlex left blank. Two remained unresolved in the accessible sources. Separately resolved the shared DOI case as two conference abstracts and quantified the effect of excluding both from the correct country and worldwide counts. [By-record audit](../outputs/tables/phase4/publisher_audit_results.csv) · [Exclusion impact](../outputs/tables/phase4/publisher_exclusion_impact.csv)
- CSET agreed on 2016-to-2024 publication growth in all 12 countries and agreed on 11 of the 12 top recent partners on common reported support. Kenya contributed only one reported partner to that comparison. CSET covers different corpora and topic definitions and supplies no local-first measure. [National comparison](../outputs/tables/phase4/cset_national_trend_summary.csv) · [Bilateral comparison](../outputs/tables/phase4/cset_bilateral_summary.csv)

### Phase 5 approval gate

1. Build final figures and tables from the primary estimates and Phase 4 sensitivity results. Preserve the 2025 extension and document the publisher-confirmed corrections.
2. Draft the reproducible research report around the four questions. Include comparability, the Nigeria definition exception, missing affiliation results, the limits of the CSET comparison, and the small country sample.
3. Check every number against its output table, update the data dictionary and methodology as needed, and package the findings for the paper team.

## Phase 5 final research outputs

- Finished the research package for all 12 countries and the 2016–2024 primary period. Preserved the 2025 extension for sensitivity. Added six figures in SVG, PDF and 400-dpi PNG, eight paper tables, and five supporting tables. Rebuilt all 32 generated files byte for byte from the tracked inputs, with no OpenAlex requests or cash spending. All 17 tests passed. [Final package](phase5_output_index.md) · [Run manifest](../outputs/reports/phase5_run_manifest.json)
- Applied the two publisher-confirmed 2017 abstract exclusions to the affected South African and worldwide science denominators in the final reporting calculations. The archived extraction and data-quality outputs retain their original counts. The final expanded cohort contains 264,296 works after the corrections. The primary AI numerator remains 179,655. [Final data completeness](../outputs/tables/final/08_data_completeness.csv) · [Publisher exclusion impact](../outputs/tables/phase4/publisher_exclusion_impact.csv)
- Assembled the results for the four research questions, baseline peer comparisons, cautious statistical interpretation, robustness qualifications and evidence links. The broad findings are growth in all 12 countries, rising national AI shares in the four African countries, and a lower average local first-author share on confirmed international work for those four countries. The report records Nigeria's sensitivity to narrower definitions, the missing-affiliation limits and the scope of the CSET validation. [Findings](findings.md) · [Final execution report](../outputs/reports/final_research_execution.md)
