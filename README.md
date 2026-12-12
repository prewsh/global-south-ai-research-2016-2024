# AI Research in the Global South, 2016–2024

A comparative bibliometric study of AI publication growth, specialization, collaboration and first authorship in twelve countries across Africa, Asia and Latin America.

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

## Storage

- `config/` fixes country eligibility, study years and data definitions.
- `data/raw/` stores local source files and OpenAlex response caches.
- `data/processed/`, `data/validation/` and `outputs/` hold data products, validation inputs and generated results.
- `src/` and `tests/` contain the reproducible scripts and checks.
