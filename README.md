# A Comparative Longitudinal Analysis of Economic Development, Income Transitions and Scientific Research Output Across Middle-Income Countries in Africa, Asia and Latin America (2015–2024)

**Research package complete through workflow Phase 7.** This repository contains the evidence, data, code, figures and tables for the study. It is the handover for the manuscript author. [Start with the handover guide](docs/research_handover.md) · [Version 1.0.0 release](https://github.com/prewsh/global-south-scientific-research-2015-2024/releases/tag/v1.0.0)

## Abstract and motivation

A country can expand scientific publishing during a period of slow economic growth or decline. The study asks how common that pattern is and whether publication trajectories differ around changes in World Bank income classification. It follows 18 selected countries across Africa, Asia and Latin America from 2015 to 2024. It combines OpenAlex publications with World Bank economic data and uses an independent Scopus-based publication series to check recorded growth. It compares annual trajectories, publication intensity, world shares and disciplinary specialization, and uses panel models to examine associations at different lags. AI is a supplementary disciplinary case study. [Proposal abstract and protocol](docs/research_protocol.md#proposal-abstract) · [Literature and research gap](docs/phase1_conception.md)

## Research questions

1. How did publication output, publications per million people and global publication share change?
2. How did research intensity move with real GDP per capita and real GNI per capita, and when did the measures diverge?
3. How did publication trajectories differ around income-group transitions and among countries with stable classifications?
4. How did publication growth and its economic associations differ across the sampled regions?
5. How did field shares and AI specialization change alongside economic conditions?

## Countries and methods

Each region contributes three lower-middle-income and three upper-middle-income countries under World Bank FY2016 classifications. The 2012–2014 baseline measures population, real GDP per person and publication output for comparability. The main panel covers **18 countries × 10 years = 180 country-years**. The 2025 extension is separate, with 11 countries eligible for the matched divergence check. [Country list](config/countries.csv) · [Sample and baseline](docs/baseline_report.md) · [Analytical datasets](docs/data_dictionary.md)

OpenAlex counts cover non-retracted articles and conference papers with defined publisher corrections. Whole counts credit each recorded affiliation country. Fractional counts divide credit by all recorded countries on the work. The primary outcome is publications per million residents. The economic analysis uses country and year effects for log levels, year effects for first differences, one- and two-year GDP lags and country-clustered uncertainty. The World Bank supplies economic indicators and income classifications, UNESCO UIS provides supplementary research inputs, NSF/Scopus provides an external publication comparison, and CSET provides a supplementary AI comparison. [Full methods](docs/research_protocol.md) · [Collection sources and terms](evidence/sources.md)

## Findings after validation

| Question | What the evidence supports |
| --- | --- |
| **RQ1 · Publication growth** | All 18 countries gained whole-count output and publications per resident in both databases over their matched periods. OpenAlex shows world-share gains for all 18. Scopus confirms gains for 16. Indonesia's growth is large in both sources and sensitive to coverage. |
| **RQ2 · Economic associations** | Growth moved in opposite directions in 45 of 180 country-years under the primary rule. Nigeria's divergence survived the external check. The economic models give mixed estimates across specifications. |
| **RQ3 · Income transitions** | There are eight July events in five countries, with six events in three countries after excluding the July 2015 boundary. The median growth gap narrows when the boundary events are removed. |
| **RQ4 · Regional paths** | The median intensity growth ranking is Asia, Africa and Latin America in the selected sample. Regional GDP slope differences remain imprecise. |
| **RQ5 · Specialization** | Across four AI definitions, national AI shares increased in 16–17 countries and relative AI specialization increased in 5–7. The major field-share shifts survive the two country-exclusion checks within OpenAlex. |

[Full findings and assessment status for each claim](docs/validated_findings.md) · [Evidence by claim](evidence/README.md)

![Country publication intensity growth in matched OpenAlex and NSF/Scopus windows](outputs/figures/phase11/01_matched_publication_growth.png)

[All six figures and their captions, in PDF, SVG and 400 dpi PNG](docs/research_handover.md#figures) · [Eight paper tables and their CSV files](outputs/tables/phase11/paper_tables.md)

## Research workflow

| Workflow phase | Work | Historical execution | Status |
| --- | --- | --- | --- |
| 1 | [Conception and literature](docs/phase1_conception.md) | 6 | Complete |
| 2 | [Design, selection and baseline](docs/baseline_report.md) | 6 | Complete |
| 3 | [Source collection](docs/phase7_collection.md) | 7 | Complete |
| 4 | [Data preparation and checks](docs/phase8_preparation.md) | 8 | Complete |
| 5 | [Statistical and bibliometric analysis](docs/phase9_findings.md) | 9 | Complete |
| 6 | [Robustness and external validation](docs/phase10_robustness.md) | 10 | Complete |
| 7 | [Final outputs and reproducibility](docs/research_handover.md) | 11 | Complete |
| 8 | [Manuscript preparation](manuscript/README.md) | 12 | Assigned to the writing partner |
| 9 | [Manuscript review and publication](manuscript/README.md#review-and-publication) | New checkpoint | Follows the draft |

The [execution tracker](docs/execution_plan.md) explains the numbering. The [research note](docs/research_note.md) is the dated record of decisions and work.

## Reproduce the research

Install Python 3.11 and Make, then run these commands from the repository root.

```sh
git clone https://github.com/prewsh/global-south-scientific-research-2015-2024.git
cd global-south-scientific-research-2015-2024
git switch --detach v1.0.0
make setup
make reproduce
```

Setup may download the pinned Python packages. Reproduction itself runs offline using the frozen public extracts and makes zero data API requests. The build verifies source checksums, replays grouped counts, rebuilds the panels and models, runs the validation checks, and regenerates the paper tables and figures. Use `make verify-data`, `make prepare`, `make analyze`, `make validate`, `make figures`, `make tables` or `make test` for individual tasks. Live acquisition has separate commands and may yield revised source data. [Detailed reproduction instructions](docs/research_handover.md#reproduce-the-package) · [Source availability](evidence/sources.md)

## Repository guide and data availability

| Location | Contents |
| --- | --- |
| [config/](config/) | Country groups, dates, indicator identifiers and query rules |
| [docs/](docs/) | Protocol, literature, methodology, phase reports, data dictionary and research note |
| [data/](data/) | Public source extracts, aggregate query receipts, clean panels and full results |
| [src/](src/) and [tests/](tests/) | Reusable acquisition, analysis and verification code |
| [outputs/](outputs/) | Paper figures, tables and legacy provenance reports |
| [evidence/](evidence/) | Claim-to-source map, source terms and verification record |
| [research_history/](research_history/) | Original 12-country AI study, dated scope changes and preserved evidence |
| [manuscript/](manuscript/) | Writing handover and later review checkpoint |

The expanded panel and validation tables are public and included in the clone. Large API caches, older work-level JSON and Parquet files, and full provider downloads stay local. The source register explains what can be downloaded again and what depends on the original extract. [Public and local inputs](evidence/sources.md)

## Limitations and research history

The countries were selected to support comparison. The sample represents neither entire regions nor all middle-income countries. Database coverage and affiliation metadata change over time. Seven preferred external country series end in 2023. We observed few income transitions and the economic estimates are associational. Research-intensive variables such as R&D expenditure and researcher density are incomplete. [Detailed limitations](docs/research_handover.md#limits-to-carry-into-the-paper)

The project began as a 12-country AI study for 2016–2024. The original results were known when the study expanded to broader scientific publishing, 18 countries, economic development and a 2015–2024 window. The original records and analyses are preserved on `main` as a historical snapshot. [Research history](research_history/README.md) · [Dated methodology amendment](docs/methodology_amendment.md)

## Contributors, citation and terms

Precious Ngwube ([prewsh](https://github.com/prewsh)) maintains the research package. The repository citation identifies this package. The research team will confirm the author list for the academic manuscript during its writing and review. To cite the code and data package, use [CITATION.cff](CITATION.cff) and identify the version you used.

The project’s original research software is released under the [MIT License](LICENSE). Third-party data, extracts, and materials retain the source terms listed in the [source register](evidence/sources.md). Cash spending across the research work was **$0**.
