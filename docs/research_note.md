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

### Remaining research work

1. Confirm the aggregate inputs for growth and specialization and reconcile the extracted AI records by country and year.
2. Finish baseline peer comparisons, validate affiliations and publication eligibility, and build the analytical datasets.
3. Run all four analyses and robustness checks. Generate tables, figures and a findings report that cites the outputs.
