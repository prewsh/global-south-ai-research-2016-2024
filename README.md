# Economic Development, Income Transitions and Scientific Research Output (2015–2024)

A comparative longitudinal study of 18 middle-income economies at baseline across Africa, Asia and Latin America. It examines whether scientific publication intensity changes alongside economic development or income-group transitions. The 2012–2014 baseline supports country comparisons. AI is a supplementary disciplinary case study. Research spending is **$0**.

**Current status.** Phase 7 source collection is complete. OpenAlex and World Bank coverage spans all 18 countries and 2012–2024, with the 2015–2024 analytical panel to be built in Phase 8. [Phase tracker](docs/execution_plan.md) · [Research note](docs/research_note.md)

| Start here | What you will find |
| --- | --- |
| [Research protocol](docs/research_protocol.md) | Full study title, proposal abstract, five research questions and planned methods. |
| [Source collection and coverage](docs/phase7_collection.md) | Verified publication counts, economic and income source tables, external benchmarks and coverage gaps. |
| [Baseline and income report](docs/baseline_report.md) | All 18 countries, annual World Bank classifications, income transitions and baseline comparison. |
| [Literature review](docs/literature_review.md) | Verified studies, overlap with the current design and the candidate contribution. |
| [Data dictionary](docs/data_dictionary.md) | Phase 6 data files, keys, units and definitions. |
| [Methodology amendment](docs/methodology_amendment.md) | Why the scope changed, which sources were reused and where to find the original study. |

## Reproduce Phases 6 and 7

Use Python 3.11 with `make setup`, then run `make test` and `make phase6`. The default Phase 6 target rebuilds five CSV outputs offline from the public frozen extracts in `data/phase6/` and the archived national baseline. To acquire baseline source counts again, the optional `make phase6-collect-baseline` command requires the local checksum-matched World Bank files and a free OpenAlex key in `.env`. The saved source manifest records the World Bank URLs and checksums. Live counts can change as the index is updated. [World Bank source manifest](data/validation/source_manifest.json) · [Phase 6 input manifest](data/phase6/phase6_inputs.json)

Run `make phase7` to rebuild the publication aggregate tables from the tracked grouped responses and verify the other frozen source tables offline. The optional `make phase7-collect` target builds from cached and live provider responses. It uses the authenticated OpenAlex budget guard, checks source versions, and caches downloads locally. [Phase 7 collection report](docs/phase7_collection.md)

## Project layout

- `config/` holds the country list, years, definitions and indicators.
- `data/phase6/` holds the verified income history and baseline comparisons. `data/phase7/` holds the expanded source tables and query manifests.
- `data/processed/` holds reusable national counts and indicator inputs. `data/raw/` is the local cache for downloads and credentials belong in the ignored `.env` file.
- `src/` and `tests/` provide the supported collection and preparation code and verification checks.
- `docs/` links decisions, current progress, sources and outputs.

The completed 2016–2024 AI study is available on the `archive/original-ai-study` branch. [Original AI research package](https://github.com/prewsh/global-south-ai-research-2016-2024/blob/archive/original-ai-study/docs/phase5_output_index.md)
