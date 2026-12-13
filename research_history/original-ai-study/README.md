# AI Research in the Global South, 2016–2024

A comparative bibliometric study of AI publication growth, specialization, collaboration and first authorship in twelve countries across Africa, Asia and Latin America.

Start with the **[final research package](docs/phase5_output_index.md)** or the **[findings report](docs/findings.md)**. Run `make phase5` to reproduce the paper tables and figures offline from the public aggregate inputs.

The [research note](docs/research_note.md) is the single running record of what we did, how we did it and what remains open. The [research protocol](docs/research_protocol.md) defines the scope and planned methods.

## Run locally

Use Python 3.11, a local terminal, and a free OpenAlex account with no prepaid balance.

1. Run `make setup` and `make test`.
2. Create a local `.env` from `.env.example` if it is absent, and enter the key as the value of `OPENALEX_API_KEY`. Git ignores this file.
3. Run `make preflight`. It checks the live account allowance, sizes the 12-country union and tests a 100-record page. Its report is written to `outputs/reports/openalex_preflight.json`.
4. Run `make counts` to write separate national and worldwide annual publication tables.
5. Review the preflight report, then run `make publications` to collect work-level records. Rerun the command to resume from a checkpoint. Cached responses are reused.

The [anonymous scoping report](outputs/reports/openalex_scout.json) gives the preliminary expanded sample size and collection estimate. Run `.venv/bin/python src/01_collect_counts.py scout` to reproduce the scoping step without a key. For preliminary national and worldwide counts, use the `scout-counts` command.

Run `make sources` to reproduce the World Bank indicators and the UNCTAD classification extract. The version and checksum of each saved source are recorded in [the source manifest](data/validation/source_manifest.json).

## Supplementary collection

- Run `make audit-counts` to verify the frozen 2016–2024 national and worldwide aggregate tables and rebuild annual 2013–2015 national counts from saved queries. It works with the archived grouped values in Git or the original local responses.
- Run `make preflight-extension`, review the separate free-allowance estimate, then run `make publications-extension` to collect the 2025 corpus. It writes `data/raw/openalex/works_2025.jsonl.gz` and separate manifests. The 2016–2024 files are outside this run.
- Run `make supplementary-counts` for the 2025 national and worldwide counts and the grouped counts needed for the AI-definition and publication-type sensitivity checks. It uses the audited primary totals and caches each new query.
- Run `make sources` to rebuild the World Bank and UNCTAD tables. The 2025 World Bank extension is a separate CSV. Blank values are source gaps.

## Prepare the analysis inputs

Run `make phase2` with the verified local OpenAlex exports in `data/raw/openalex`. The target checks those files against their extraction manifests and runs offline. It creates separate Parquet datasets in `data/processed/phase2/primary` and `data/processed/phase2/extension`. To rebuild the annual panels and quality report from existing Parquet, run `make country-year`.

The [2016–2024 country-year CSV](data/processed/country_year_2016_2024.csv), [2025 extension CSV](data/processed/country_year_2025.csv), [reconciliation table](outputs/tables/phase2_count_reconciliation.csv) and [quality report](outputs/reports/phase2_data_quality.json) are available in Git. The original cached archives and the work- and author-level Parquet datasets are stored locally. See the [data dictionary](docs/data_dictionary.md) for keys and units.

## Main research analysis

Run `make phase3` from the prepared Phase 2 datasets. It uses the saved 2016–2024 country-year panel and local primary work–country Parquet, and makes no API requests. The [Phase 3 method](docs/phase3_analysis_method.md), [result tables](outputs/tables/phase3) and [preliminary findings](outputs/reports/phase3_findings.md) are public. The 2025 extension is reserved for sensitivity analysis.

## Robustness and external validation

Run `make phase4` with the prepared datasets, frozen CSET archives and archived grouped counts to rebuild the quantitative checks offline. `make phase4-fractional` is the guarded OpenAlex collection command for the fractional denominator buckets if they ever need refreshing. The [validation method](docs/phase4_validation_method.md), [Phase 4 tables](outputs/tables/phase4) and [robustness and validation report](outputs/reports/phase4_robustness_validation.md) describe the checks and results.

## Storage

- `config/` fixes country eligibility, study years and data definitions.
- `data/raw/` stores local source files and OpenAlex response caches.
- `data/processed/`, `data/validation/` and `outputs/` hold data products, validation inputs and generated results.
- `src/` and `tests/` contain the reproducible scripts and checks.
