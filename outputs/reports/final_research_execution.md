# Final research execution report

The five research phases are complete. The approved scope remains **12 countries, 2016–2024, and four research questions**. The 2025 records are a separate sensitivity extension. The results, method, code, publication tables and figure formats are indexed in the [final research package](../../docs/phase5_output_index.md). The [findings report](../../docs/findings.md) is written for the paper team.

## Work completed

| Phase | Deliverable and verification |
| --- | --- |
| 1. Collection | Archived OpenAlex primary and expanded metadata, national and worldwide benchmarks, baseline counts, 2025 extension, World Bank indicators and the frozen UNCTAD classification. [Primary manifest](extraction_manifest.json) · [2025 manifest](extraction_manifest_2025.json) · [Source manifest](../../data/validation/source_manifest.json) |
| 2. Preparation | Built the local Parquet datasets and the 108-row primary panel and 12-row extension. All 480 focal-country count comparisons matched the saved OpenAlex aggregates before the publisher audit. [Preparation data quality](phase2_data_quality.json) · [Reconciliation table](../tables/phase2_count_reconciliation.csv) |
| 3. Analysis | Calculated national and worldwide comparisons, growth, proportional and relative specialization, collaboration and local first authorship. Assessed baseline peers and ran exploratory small-sample comparisons. [Phase 3 method](../../docs/phase3_analysis_method.md) · [Phase 3 findings](phase3_findings.md) |
| 4. Robustness and validation | Tested definitions and windows, pooled denominators, missing affiliations and authorship, and country exclusions. Cross-checked comparable CSET trends and manually verified publisher metadata. [Phase 4 report](phase4_robustness_validation.md) |
| 5. Final outputs | Produced six figures in SVG, PDF and 400-dpi PNG, eight paper tables, supporting analytical tables and a final findings report. Replayed the two verified abstract exclusions in the national and worldwide reporting denominators while retaining the archived source panels. [Final package](../../docs/phase5_output_index.md) · [Phase 5 manifest](phase5_run_manifest.json) |

## Reproduce the final package

Use the public Git checkout and Python dependencies in `requirements.txt`. Run `make setup`, `make test`, and `make phase5`. The Phase 5 target builds from the tracked aggregate tables and source-verified correction, with no OpenAlex requests. To rebuild earlier publication-level processing, use the preserved OpenAlex exports, source manifests and optional local CSET datasets as documented in the repository README. The earlier scripts preserve the original 2016–2024 and 2025 snapshots separately. [README](../../README.md) · [Data dictionary](../../docs/data_dictionary.md)

**Cash spending: $0.** OpenAlex usage stayed within the free daily allowance. Paid APIs, compute, storage and database subscriptions were unnecessary. [Collection balance](extraction_manifest.json) · [Phase 1 balance](extraction_manifest_2025.json) · [Phase 4 balance](phase4_run_manifest.json)

## Repository handoff

The public repository contains the study's country-year datasets, all analytical tables, figure exports, quality reports and reproducible code. Keep the targeted eligibility correction together with the frozen provenance. The raw API responses and large publication- and authorship-level datasets remain in the local project archive. The final reporting prioritizes the sampled-country results and labels the small-sample statistical comparisons as exploratory. [Research note](../../docs/research_note.md)
