# Phase 10 external bibliometric validation

**All 18 countries had higher endpoint publication counts in both OpenAlex and the matched NSF/Scopus series.** The size of the increase often differed. The datasets agreed on the direction of annual count growth in **150 of 173** matched country-years. They also differed on whether every country gained world publication share. The comparable Scopus share rose for 16 of 18 countries. It fell for Brazil and Mexico while their OpenAlex shares rose. [Country comparisons](../data/phase10/external_country_validation.csv) · [Annual comparisons](../data/phase10/external_annual_validation.csv)

## Matching the data

For 11 countries, the primary benchmark is the NSF 2026 Table S17 whole-count series through 2024. For the other seven, NSF Table SDISC-21 supplies whole counts through 2023. Both comparisons start in 2015. Where the releases overlap, the results also include a common 2015–2023 check in SDISC-21. The tables retain starting and ending levels, absolute count differences, percentage growth differences, global share changes, annual signs, average absolute annual percentage-point gaps and rank correlations. The reported count growth gap is OpenAlex percentage growth minus Scopus percentage growth. [NSF 2026 release](https://ncses.nsf.gov/pubs/nsbsep20261/downloads) · [NSF topical tables](https://ncses.nsf.gov/pubs/nsb20257/supplemental-tables)

OpenAlex counts eligible articles and conference papers across its indexed corpus. The NSF sources use selected Scopus science and engineering journals and conference proceedings, so their total counts and coverage differ. The World Bank scientific publication indicator derives from NSF/Scopus and is part of the same source family. Table SDISC-6 gives author-weighted fractional counts through 2023. The corresponding OpenAlex sensitivity allocates equal fractional credit across recorded countries. The CSET comparison pairs its AI article series with the closest OpenAlex article-only AI definition for the available 2016–2024 years, and the two topic classifications differ. [World Bank source methodology](https://databank.worldbank.org/metadataglossary/environment-social-and-governance-%28esg%29-data/series/IP.JRN.ARTC.SC) · [CSET release](https://zenodo.org/records/22772306)

## Country-level whole-count check

The country table uses each country's latest comparable endpoint. The complete CSV also records absolute changes and gaps, share of each database's worldwide universe and matched-year divergence counts. [Complete country-level table](../data/phase10/external_country_validation.csv)

| Country | End year | OpenAlex count growth | NSF/Scopus count growth | Gap (percentage points) | Annual signs agreed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Algeria | 2023 | 17.4% | 95.5% | -78.1 | 7/9 |
| Bangladesh | 2024 | 214.4% | 359.9% | -145.6 | 8/10 |
| Bolivia | 2023 | 107.4% | 73.4% | +34.0 | 9/9 |
| Botswana | 2023 | 95.9% | 174.0% | -78.0 | 7/9 |
| Brazil | 2024 | 59.3% | 28.4% | +30.8 | 8/10 |
| Colombia | 2024 | 42.2% | 93.2% | -51.0 | 9/10 |
| Egypt | 2024 | 190.7% | 168.7% | +22.0 | 10/10 |
| Guatemala | 2023 | 202.9% | 73.8% | +129.1 | 6/9 |
| Honduras | 2023 | 26.2% | 280.2% | -254.0 | 8/9 |
| Indonesia | 2024 | 982.1% | 782.6% | +199.5 | 10/10 |
| Kazakhstan | 2023 | 374.4% | 244.1% | +130.3 | 8/9 |
| Kenya | 2023 | 153.2% | 112.4% | +40.8 | 8/9 |
| Malaysia | 2024 | 122.7% | 85.2% | +37.5 | 9/10 |
| Mexico | 2024 | 66.3% | 49.9% | +16.4 | 8/10 |
| Nigeria | 2024 | 265.6% | 257.8% | +7.8 | 9/10 |
| Pakistan | 2024 | 353.3% | 237.9% | +115.4 | 9/10 |
| South Africa | 2024 | 60.4% | 68.8% | -8.5 | 8/10 |
| Thailand | 2024 | 206.8% | 135.2% | +71.6 | 9/10 |

## Nigeria and Indonesia

**Nigeria.** OpenAlex publications rose from **15,594 to 57,013** and Scopus-indexed publications rose from **4,587 to 16,414**. The increase was **265.6%** in OpenAlex and **257.8%** in the independent benchmark. Using the same population series, publication intensity grew **12.97%** per year in OpenAlex and **12.70%** in the Scopus series. Real GDP per capita fell **1.18%** per year. This supports the decade-long research–economic divergence even with a substantially different publication denominator. Annual publication growth agreed in nine of ten years. [Country-level comparisons](../data/phase10/external_country_validation.csv) · [Annual evidence](../data/phase10/external_annual_validation.csv)

**Indonesia.** OpenAlex counts rose from **59,119 to 639,736**, up **982.1%**. The Scopus benchmark rose from **5,749 to 50,743**, up **782.6%**. The directions agreed in all ten years. Scopus therefore supports a large rise in recorded publishing. The difference in magnitude and the much broader OpenAlex corpus leave room for coverage and attribution differences in both databases. [Country-level comparisons](../data/phase10/external_country_validation.csv) · [Venue and coverage investigation](phase10_publication_coverage.md)

Across all matched country-years, GDP per person and research intensity moved in opposite directions in **42 of 173** using OpenAlex and **48 of 173** using the preferred Scopus counts. Both use publications per million people and the same ±0.5% rule. The count of divergences depends on the bibliometric source and year window. [Matched annual evidence](../data/phase10/external_annual_validation.csv) · [Robustness report](phase10_robustness.md)

## Common window, fractional counting and AI

Across the common 2015–2023 whole-count window, both sources show gains in publications and publications per resident in all 18 countries, with 140 of 162 annual growth signs agreeing. With fractional counts, the two sources agree on 124 of 162 annual directions. In the fractional sensitivity, 16 countries had higher OpenAlex intensity and all 18 had higher NSF intensity in 2023 than in 2015. Equal credit per recorded country and credit weighted by author affiliation are different allocation rules. [External benchmark summary](../data/phase10/external_benchmark_summary.csv)

The CSET AI article series and closest OpenAlex article series show increasing endpoint counts in all 18 countries from 2016 to 2024. Annual growth signs agreed in 106 of 142 years in which both available prior counts allowed percentage growth to be calculated. This is a count comparison under different topic definitions. It does not validate the OpenAlex worldwide AI share. [CSET comparison by country](../data/phase10/external_country_validation.csv) · [CSET release](https://zenodo.org/records/22772306)
