# Research history

The earlier AI project used a 12-country sample and the 2016–2024 primary period. The expanded study follows 18 countries between 2015 and 2024, with publication intensity across scientific fields as the primary outcome. The decision to expand came after the original AI findings were known. The new scope adds economic trajectories and World Bank income transitions, and treats AI as a secondary case. [Dated methodology amendment](../docs/methodology_amendment.md) · [Expanded protocol](../docs/research_protocol.md)

## Original AI study files on main

The directory [original-ai-study/](original-ai-study/) contains the **129 files tracked** at the completed original AI-study commit. They were copied on 13 December 2026 and retain their original content and paths inside the directory. The [SHA-256 manifest](snapshot_manifest.json) verifies the copy against the snapshot. The backup branch remains at commit `3beb0dfce2703223eaee8c25eebad3b8655700a2`. [Original Git commit](https://github.com/prewsh/global-south-scientific-research-2015-2024/commit/3beb0dfce2703223eaee8c25eebad3b8655700a2)

| Original activity | Preserved record |
| --- | --- |
| Research problem, country selection and measurements | [Original protocol](original-ai-study/docs/research_protocol.md), [country selection](original-ai-study/config/countries.csv) and [dated research note](original-ai-study/docs/research_note.md) |
| Phase 1. Collection | [Extraction manifest](original-ai-study/outputs/reports/extraction_manifest.json), [query definitions and response buckets](original-ai-study/outputs/reports/openalex_scout_counts.json), [supplementary queries](original-ai-study/outputs/reports/openalex_supplementary_counts.json) and [source fingerprints](original-ai-study/data/validation/source_manifest.json) |
| Phase 2. Preparation | [Data dictionary](original-ai-study/docs/data_dictionary.md), [data quality](original-ai-study/outputs/reports/phase2_data_quality.json) and [reconciliation](original-ai-study/outputs/tables/phase2_count_reconciliation.csv) |
| Phase 3. Analysis | [Methods](original-ai-study/docs/phase3_analysis_method.md) and [original analysis findings](original-ai-study/outputs/reports/phase3_findings.md) |
| Phase 4. Robustness | [Validation methods](original-ai-study/docs/phase4_validation_method.md), [validation results](original-ai-study/outputs/reports/phase4_robustness_validation.md) and [UNCTAD crosswalk](original-ai-study/data/validation/unctad_development_status.csv) |
| Phase 5. Outputs | [Final original findings](original-ai-study/docs/findings.md), [original figures and tables](original-ai-study/docs/phase5_output_index.md), [code](original-ai-study/src/) and [tests](original-ai-study/tests/) |

The original snapshot has no standalone, systematic literature-search log. The original protocol and note preserve the early rationale and source checks. The [expanded targeted literature search](../docs/literature_review.md) was recorded separately when the scope changed. Historical instructions refer to their own project root. The original aggregate reporting can be rebuilt with the archived Makefile, while work-level rebuilds require the original local inputs identified in the archive's manifest. [Original reproduction guide](original-ai-study/README.md) · [Data availability](../evidence/sources.md)

To rebuild the original aggregate report, run these commands with a separate Python 3.11 environment. The original dependency file includes DuckDB and PyArrow.

```sh
cd research_history/original-ai-study
make setup
make test
make phase5
```

Run this in a throwaway copy when checking the archived bytes. The archived reporting targets regenerate outputs inside the historical project directory.
