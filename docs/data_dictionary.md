# Data dictionary

## Phase 6 datasets

| File | Key | Contents |
| --- | --- | --- |
| [countries.csv](../config/countries.csv) | `iso2` | ISO alpha-2 code used by OpenAlex, ISO alpha-3 code used by the World Bank, display name, geographic region and verified fixed FY2016 income group. |
| [income_history.csv](../data/phase6/income_history.csv) | `iso3`, `calendar_year` | Country metadata, fixed FY2015 alternative, July and January classifications, fiscal-year labels, GNI reference year and flags. Contains 180 classification observations. |
| [income_transitions.csv](../data/phase6/income_transitions.csv) | `iso3`, `calendar_year` | Income history restricted to years in which the July group differs from the January group. |
| [baseline_country_year.csv](../data/phase6/baseline_country_year.csv) | `iso3`, `year` | Population, real GDP per capita PPP, OpenAlex publications, annual research intensity and publication count provenance for 2012–2014. |
| [baseline_profiles.csv](../data/phase6/baseline_profiles.csv) | `iso3` | Country means of the annual baseline measures, pooled research intensity and standardized logs of the three peer-screen variables. |
| [baseline_peer_distances.csv](../data/phase6/baseline_peer_distances.csv) | `country_a`, `country_b` | One row per cross-region pair in the same FY2016 category, with signed standardized gaps and a baseline similarity flag. |
| [phase6_inputs.json](../data/phase6/phase6_inputs.json) | Source-dependent | Verified source checksums, workbook extracts by fiscal year, baseline economic values, OpenAlex grouped counts, timestamps, live allowance evidence and overlap checks. |

Income values use `low_income`, `lower_middle_income`, `upper_middle_income` and `high_income`. `july_fiscal_year` is calendar year + 1. `january_fiscal_year` is calendar year. `gni_reference_calendar_year` is the calendar year used for the July group and is calendar year − 1. `effective_date` is ISO 8601. `transition_direction` is `up`, `down` or `stable`. `baseline_boundary_event` marks upward or downward events in July 2015.

Population is a person count and GDP per capita PPP is in constant 2021 international dollars. Scientific publications are whole attributed work counts. Annual research intensity is publications per million residents. Pooled baseline intensity uses the three-year sum of publications and the three-year sum of population. The distance is the root mean square of the three signed standardized log gaps. A pair passes the baseline screen at root mean square ≤ 1 and maximum absolute standardized gap ≤ 1.5.

Archived inputs in [data/processed](../data/processed/) are provenance and reuse candidates. Their coverage and definitions are recorded in the [methodology amendment](methodology_amendment.md). The 180-row merged analytical panel is a Phase 8 product. Any missing source value in that panel will be null, with its coverage documented.
