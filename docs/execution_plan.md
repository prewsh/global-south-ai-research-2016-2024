# Research workflow and handover checkpoints

The expanded project uses a $0 budget. Workflow numbering starts from conception. The historical execution numbers remain in filenames, manifests, commits and dated notes so the evidence can be traced to the work as it happened. The original AI study has its own Phases 1–5. [Original history](../research_history/README.md)

| Workflow phase | Activity | Historical execution phase | Status and record |
| --- | --- | --- | --- |
| 1 | Research conception and literature | 6 | Complete. [Research problem and literature](phase1_conception.md) |
| 2 | Research design and sample | 6 | Complete. [Protocol](research_protocol.md) and [baseline](baseline_report.md) |
| 3 | Sourcing and collection | 7 | Complete. [Source collection](phase7_collection.md) |
| 4 | Data preparation and validation | 8 | Complete. [Clean analytical data](phase8_preparation.md) |
| 5 | Statistical and bibliometric analysis | 9 | Complete. [Five research questions](phase9_findings.md) |
| 6 | Robustness and external validation | 10 | Complete. [Checks](phase10_robustness.md) and [validated findings](validated_findings.md) |
| 7 | Final outputs and reproducibility | 11 | Complete. [Research handover](research_handover.md) |
| 8 | Manuscript writing | 12 | Writing partner. [Manuscript handover](../manuscript/README.md) |
| 9 | Final review and publication | New checkpoint | Research lead and writing partner, after the draft. [Review and publication](../manuscript/README.md#review-and-publication) |

The steps below retain their historical execution labels.

## Phase 7 collection plan used

1. Audit the archived national, worldwide, fractional and article-only totals for the 11 previously covered sample countries. Preserve the 2015 national science counts and the 2016–2024 world benchmarks where filters and snapshots match. Reuse the 2012–2014 baseline and verified historical workbook. Check whether the two publisher-verified exclusions still appear in matching live aggregates before making any adjustments.
2. Use the World Bank source ZIPs already in the cache to extract the expanded 2012–2024 population, GDP per capita and available research inputs. Fill the GNI and GDP growth series and retain missing R&D or researcher data. Use official indicator releases and archive their provenance.
3. Check the live OpenAlex free account, remaining allowance, zero prepaid balance, unit price and reset. Pilot the current whole-count and primary-field queries. Reconcile year buckets and one work per primary field, including works without an assigned field. Preserve any archived queries that are compatible with the pilot.
4. Collect missing groups. Use one year-group query per country or world scope for science and AI where possible. Plan a separate field-group query per country-year and world-year because OpenAlex topic-hierarchy groupings run on their own. Use up to 100 buckets, cache successful responses and retain the existing free allowance reserve. Pause for the daily reset if required. [Grouping documentation](https://help.openalex.org/api/grouping/) · [Live allowance documentation](https://help.openalex.org/api/authentication/)
5. Retrieve NSF's published Scopus-based country series and record its covered subjects, years and counting rules. The World Bank scientific journal series draws on NSF/Scopus, so those two extracts represent one benchmark family. Compare adjusted OpenAlex trends with comparable benchmark coverage in Phase 10. [NSF publication series](https://ncses.nsf.gov/pubs/nsbsep20261/figure/29) · [World Bank indicator metadata](https://databank.worldbank.org/metadataglossary/environment-social-and-governance-%28esg%29-data/series/IP.JRN.ARTC.SC)

### Preliminary request envelope retained for provenance

The upper planning scenario for one complete query per grouped scope is **285 grouped requests** for core collections before reuse. This allows 38 year-grouped science and AI requests (18 countries plus world, two metrics) and 247 primary-field requests (19 scopes × 13 years, including the baseline). At the Phase 6 list rate, this uses **$0.0285 of free allowance** before retries, with roughly 4–8 minutes of active request time at the observed Phase 6 pace. It is a planning estimate. Capture the final count, runtime and live allowance in the Phase 7 preflight after validating fields and known exclusions. Article-only science and AI would add up to 38 grouped calls. A separate full fractional collection would add roughly 470 grouped calls before reuse, subject to grouping and denominator feasibility. Cash spending remains $0. No work-level extraction is planned for the main analysis. [Measured Phase 6 request and allowance data](../data/phase6/phase6_inputs.json)


## Phase 8 preparation steps

1. Check the country code and year keys across the frozen sources and build the 180-row primary dataset, with the 54-row baseline separate.
2. Join historical income classifications and label changes against the correct fiscal year. Preserve both the July primary alignment and the January sensitivity.
3. Compute research intensity, publication shares and growth, and create the one- and two-year economic lags. Use baseline values for 2015 growth. Preserve missingness and compatible numerator and denominator universes.
4. Verify the expected 18 × 10 panel, the original transition ledger, and field and science totals. Summarize coverage and stop for review. [Phase 7 handoff](phase7_collection.md#phase-8-handoff)


## Phase 9 analysis steps

1. Describe annual publication growth, research intensity and global publication share across all 18 countries.
2. Examine when research intensity and real GDP per capita grew at different rates. Fit the specified country and year fixed-effects and first-difference models, check contemporaneous and lagged associations, and record which observations each model uses.
3. Compare the income transition histories and stable cases descriptively. Examine regional patterns within the fixed baseline income groups and check whether the available countries support exploratory interactions.
4. Compare field composition and AI specialization using the verified national and worldwide denominators. Organize the findings and uncertainty around the five research questions, then stop for review. [Analysis protocol](research_protocol.md#outcomes-and-analysis)


## Phase 10 validation steps

1. Compare matched OpenAlex growth with the frozen NSF/Scopus and CSET benchmarks. Use World Bank publication metadata to document the overlap with NSF/Scopus. Check whether coverage or journal/source composition explains unusually large changes, including Indonesia's publication series.
2. Check whole and fractional counts, article-only and strict AI definitions, alternative economic indicators, the FY2015 comparison, and January transition timing.
3. Examine the effect of individual countries, pandemic-period exclusions and the divergence threshold. Use the 2025 extension only for countries with matched data and report that subset separately.
4. Review uncertainty, model support and influence. Document which Phase 9 findings hold up, then stop for the Phase 10 review. [Phase 9 findings](phase9_findings.md)


## Phase 11 proposed work

These were the approved packaging steps. [Completed deliverables](research_handover.md)

1. Prepare a versioned package of cleaned public data, reproducible scripts, an updated data dictionary and source manifests.
2. Prepare manuscript-ready figures and tables using the Phase 10 assessments and link each number to its source output.
3. Reproduce the package from a fresh checkout, verify figure and table values, and record remaining limitations and any independent review.
4. Bring the final research package back for review before manuscript drafting.
