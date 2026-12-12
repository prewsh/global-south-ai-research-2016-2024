# Research project instructions

- Keep the twelve countries in config/countries.csv, the 2016–2024 study window, and all four research questions. Any change to these requires the user's approval.
- Spend $0. Use open data and open-source software. Keep credentials and raw caches out of Git. The repository is public with the project owner’s approval. Commit reproducible code, documentation, and disclosure-safe aggregates.
- Read docs/research_protocol.md and docs/research_note.md before working. Update the one research note after each meaningful work session with dated actions, source versions, evidence, decisions, limitations and open items.
- Run the authenticated OpenAlex preflight before collecting publication-level data. Prefer grouped counts, use cursor paging and a local cache, and preserve a daily budget reserve. Stop on an unverified budget or when the reserve would be crossed.
- Keep missing values visible, distinguish planned work from verified outputs, and trace every finding to a generated result.
