# Methodology and repository amendment

On 12 December 2026 the project expanded from an AI bibliometric study to a study of economic development, income transitions and national scientific research output. The active project covers 18 countries from 2015 through 2024, with a 2012–2014 baseline. The primary outcome is total eligible scientific publications per million people. AI remains a disciplinary case study. The original study had been completed and its results were known when the amendment was adopted. Phase 6 reviewed only the expanded baseline and official income histories before freezing the main protocol. [Expanded protocol](research_protocol.md) · [Original study archive](https://github.com/prewsh/global-south-ai-research-2016-2024/tree/archive/original-ai-study)

## Repository structure

- `main` contains the current country sample, protocol, phase tracker, baseline results, research note, reproducible tools and reusable inputs.
- `archive/original-ai-study` points to the completed original Phase 5 commit `3beb0dfce2703223eaee8c25eebad3b8655700a2`. The verified branch contains the original methodology, findings, scripts, public tables, and figures. Its original companion raw files remain in the local project cache. [Archival package](https://github.com/prewsh/global-south-ai-research-2016-2024/blob/archive/original-ai-study/docs/phase5_output_index.md)

The prior findings, reports, 18 figure files (six figures in three formats), publication tables, AI-specific processed panels, UNCTAD cooperation crosswalk, phase-specific entry points and their tests were removed from the active branch. The current README, Makefile, country configuration, study settings, data dictionary, research note, and project instructions use the expanded scope. Source readers, guarded OpenAlex requests, grouped count validation and fractional denominator arithmetic were retained in the active tools. For the exact changed paths, compare `archive/original-ai-study` with `main`. [GitHub comparison](https://github.com/prewsh/global-south-ai-research-2016-2024/compare/archive/original-ai-study...main)

## Preserved source inputs

| Input | Use and coverage |
| --- | --- |
| [National aggregates](../data/processed/scout_publication_counts.csv) and [world aggregates](../data/processed/scout_publication_counts_world.csv) | 2016–2024 science and AI, with eleven national series overlapping the current sample. Check the matching archived query definitions before reuse. |
| [Baseline archives](../data/processed/baseline_publication_counts.csv) | 2013–2015 national science. The 2015 rows are potential main-period inputs. Phase 6 checked six overlap values and reused sixteen unchanged 2013–2014 rows. |
| [Article and AI count variants](../data/processed/publication_sensitivity_counts.csv) and [2025 aggregates](../data/processed/publication_counts_2025.csv) | Alternative compatible whole counts and a possible sensitivity extension, subject to coverage and eligibility checks. |
| [Fractional counts](../data/processed/archived_fractional_country_year_2016_2024.csv) and [query provenance](../outputs/reports/phase4_fractional_query_manifest.json) | The original fractional aggregation can support validation and reuse where definitions match. |
| [World Bank indicators](../data/processed/worldbank_indicators.csv) and [source manifest](../data/validation/source_manifest.json) | Archived indicator panel plus local population, GDP and supplementary ZIP downloads. The cached ZIPs cover additional countries and earlier years. |
| [Extraction manifest](../outputs/reports/extraction_manifest.json), [2025 manifest](../outputs/reports/extraction_manifest_2025.json), [national/world grouped provenance](../outputs/reports/openalex_scout_counts.json), and [supplementary query provenance](../outputs/reports/openalex_supplementary_counts.json) | Fingerprints, definitions and counts for saved OpenAlex inputs. Large local response archives and original publication-level files remain available as research inputs. |
| [Publisher-confirmed exclusions](../data/validation/publisher_confirmed_exclusions.csv) | Evidence for excluding two conference abstracts if their OpenAlex records are present under an expanded aggregate filter. |

Eleven original countries are in the expanded sample. Algeria, Botswana, Thailand, Kazakhstan, Bolivia, Guatemala and Honduras were added. Vietnam is part of the original archived AI study. The country selection and 2012–2014 comparability checks were documented before collecting the expanded main-period publication counts. [Country configuration](../config/countries.csv) · [Baseline report](baseline_report.md)
