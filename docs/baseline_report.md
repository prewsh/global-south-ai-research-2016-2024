# Phase 6 baseline and income history

All 18 proposed countries match the intended World Bank FY2016 class. The sample has three lower-middle-income and three upper-middle-income countries in each of Africa, Asia and Latin America. FY2015 classified Kenya and Bangladesh as low income. The other 16 countries have the same baseline label under FY2015 and FY2016. These results come from the cached official workbook, verified against its recorded checksum. [Country list](../config/countries.csv) · [Income history](../data/phase6/income_history.csv) · [Phase 6 sources](../data/phase6/phase6_inputs.json)

## Annual classifications

Each column uses the World Bank classification effective on 1 July of the indicated calendar year. **LM** means lower-middle income and **UM** means upper-middle income. **L** means low income. In the 2015 January column, the classification then in force was FY2015. [World Bank classification method](https://datahelpdesk.worldbank.org/knowledgebase/articles/378834-how-does-the-world-bank-classify-countries)

| Country | Jan 2015 | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Nigeria | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM |
| Egypt | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM |
| Kenya | L | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM |
| South Africa | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM |
| Algeria | UM | UM | UM | UM | UM | UM | LM | LM | LM | LM | UM |
| Botswana | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM |
| Pakistan | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM |
| Indonesia | LM | LM | LM | LM | LM | LM | UM | LM | LM | UM | UM |
| Bangladesh | L | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM |
| Malaysia | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM |
| Thailand | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM |
| Kazakhstan | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM |
| Bolivia | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM |
| Guatemala | LM | LM | LM | LM | UM | UM | UM | UM | UM | UM | UM |
| Honduras | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM | LM |
| Brazil | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM |
| Colombia | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM |
| Mexico | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM | UM |

There are eight transitions across five countries, including two upward moves on the July 2015 baseline date. The six subsequent events occurred in Guatemala, Indonesia and Algeria. Indonesia and Algeria changed in both directions. Thirteen countries have no transition over the full window when the baseline boundary events are included. [Transition records](../data/phase6/income_transitions.csv)

| Effective year | Changes |
| --- | --- |
| 2015 | Kenya and Bangladesh, L → LM |
| 2018 | Guatemala, LM → UM |
| 2020 | Indonesia, LM → UM. Algeria, UM → LM |
| 2021 | Indonesia, UM → LM |
| 2023 | Indonesia, LM → UM |
| 2024 | Algeria, LM → UM |

## Baseline comparability

Baseline population, real GDP per capita PPP, scientific output and research intensity are complete for all 54 calendar-year observations from 2012 to 2014. Within each FY2016 group, compare cross-region country pairs using standardized logs of mean population, mean real GDP per capita PPP and mean scientific output. Standardize each measure across the 18 countries. Use research intensity as a separate descriptive metric because it already combines population and publications. The retained screen requires root mean square standardized gap ≤ 1 and maximum absolute component gap ≤ 1.5. This is a descriptive rule used in the original design. [Baseline annual data](../data/phase6/baseline_country_year.csv) · [Country profiles](../data/phase6/baseline_profiles.csv) · [Pair distances](../data/phase6/baseline_peer_distances.csv)

Twenty-one of 54 cross-region pairs meet both thresholds. Among the closest same-income candidates in each region, Nigeria, Egypt and Kenya clear the screen in Asia. Their closest Latin American candidates fall outside the thresholds. Botswana's nearest candidates in both comparison regions fall outside the screen. South Africa–Colombia and Algeria–Colombia are the closest Latin American pairs for those African countries. The selection remains balanced by income label. The distances qualify the comparisons used in the paper. [Full pair screen](../data/phase6/baseline_peer_distances.csv)

| African country | Closest Asian country | Distance | Closest Latin American country | Distance |
| --- | --- | ---: | --- | ---: |
| Nigeria | Indonesia | 0.38 | Bolivia | 1.62 |
| Egypt | Indonesia | 0.54 | Bolivia | 1.51 |
| Kenya | Bangladesh | 0.60 | Honduras | 1.13 |
| South Africa | Thailand | 0.25 | Colombia | 0.13 |
| Algeria | Thailand | 0.38 | Colombia | 0.23 |
| Botswana | Kazakhstan | 1.17 | Colombia | 1.76 |

## Collection and verification

Phase 6 used 18 new grouped OpenAlex requests for the missing baseline counts and overlap checks. The six 2013–2014 overlaps for Kenya, Indonesia and Colombia matched exactly. The remaining 16 archived country-year counts were reused. Before collection the free daily limit was $1.00, with $0.6354 remaining and $0 prepaid. The baseline run used $0.0018 of that allowance and left $0.6336. Cash spend was $0. Population and real GDP per capita came from the saved 11 November 2026 World Bank releases. The aggregate queries, time stamps and version fingerprints are in the input manifest. [Phase 6 input manifest](../data/phase6/phase6_inputs.json)
