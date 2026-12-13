# Research protocol

## Scope and four research questions

The study covers 2016–2024 inclusive. The twelve countries are Nigeria, Egypt, Kenya and South Africa in Africa, Pakistan, Indonesia, Vietnam, Bangladesh and Malaysia in Asia, and Brazil, Colombia and Mexico in Latin America. They are a fixed comparative sample. Inference applies to the selected countries. Collect 2025 as a separate sensitivity extension, with the same eligibility criteria and country scope. Evaluate it for indexing and indicator coverage before using it in sensitivity results.

1. **Growth.** How did annual AI publication output change across these countries?
2. **Specialization.** How did AI's share of each country's scientific output change relative to worldwide output?
3. **Collaboration.** How did domestic, South–South and North–South collaboration differ across countries and over time?
4. **Leadership.** How often did first authors of internationally co-authored AI papers have an institutional affiliation in the focal country?

The main comparison asks whether growth in African AI publication output was accompanied by greater specialization and first-author representation, and how these changes compare with selected Asian and Latin American peers.

## Eligibility and comparison groups

Use OpenAlex research articles and full conference papers with publication years from 2016 through 2024. Exclude retracted works, standalone preprints and all work types outside articles and full conference papers. Use identical work-type and date criteria for the AI numerator and total research denominator. Attribute a work to every study country represented by a recorded author affiliation. Count each unique OpenAlex work once in worldwide and 12-country union totals. [OpenAlex work types](https://help.openalex.org/data/work-types/)

The primary AI definition is any assigned topic in subfield 1702, Artificial Intelligence. The strict definition requires the primary topic to be in 1702. The expanded definition accepts any assigned topic in either 1702 or 1707, Computer Vision and Pattern Recognition. Fetch the expanded union once per publication year for work-level analysis and derive all three flags locally. Keep the 2025 extension and its count and extraction manifests separate from the primary years. [OpenAlex topics](https://help.openalex.org/data/topics/)

Use historical World Bank FY2016 income groups. For economic comparability, average 2013–2015 population, constant PPP GDP per capita and eligible OpenAlex scientific output. Compare distances after standardizing the three baseline measures on a log scale, within income group where feasible. Report component values and distances. Leave peer assignments open until all three measures can be checked. [World Bank classification](https://datahelpdesk.worldbank.org/knowledgebase/articles/906519-world-bank-country-and-lending-groups) · [World Development Indicators](https://datatopics.worldbank.org/world-development-indicators/)

## Metrics and denominators

- Use grouped national and worldwide work counts for trends, 2016–2024 growth and CAGR, global AI share, AI publications per million inhabitants, national AI share and the ratio of national AI share to worldwide AI share. CAGR spans eight intervals and is undefined when the starting count is zero.
- Compare 2016–2018, 2019–2021 and 2022–2024. For three-year rates, pool the year's numerator and denominator counts. Preserve annual rates.
- Classify collaboration relative to each focal country. Domestic requires the focal country alone and resolved affiliation coverage. A known developing foreign partner yields South–South when other affiliations cannot alter that classification. A known developed foreign partner yields North–South. Flag known mixed partnerships. Use Unknown where evidence cannot resolve the category. Retain the unknown category in the denominator for the four category shares. Flag multiple-country affiliations supplied by one author and track confirmed cross-border co-authorship separately.
- Use a saved UNCTAD developed/developing economy classification for all partner economies. Apply the same retrieved version across all study years. Keep unmatched or ambiguous codes visible. [UNCTAD classifications](https://unctadstat.unctad.org/EN/Classifications.html)
- For leadership, use confirmed cross-border co-authored work with known first-author affiliation. Count focal-country affiliation in the inclusive measure and test focal-only affiliation in a sensitivity analysis. Record missing first-author affiliation separately. First authorship measures affiliation-based representation. Country refers to institutional location.
- In work-level fractional counts, allocate equal shares across the distinct recorded affiliation countries, including nonsample countries. Flag incomplete affiliations. Any fractional specialization sensitivity requires a compatible fractional total research denominator.

## Operational rules used in Phase 2

- Use the archived API retraction filter where the original selected fields omit a record-level retraction flag. Check the exported year, document type and assigned topics against the protocol. Preserve missing title, DOI or inconsistent day-level dates as quality fields where the publication year and eligibility are usable.
- Take the union of countries in OpenAlex’s authorship country field and matched institution codes. Keep the original API country set for reconciliation and retain country codes without a UNCTAD mapping. Keep unmatched affiliation strings for later validation. Unlinked text alone signals a parsing limitation; it does not prove an additional country.
- Infer a cross-border author pair when distinct byline entries supply a focal-country affiliation and a foreign affiliation. Keep single-author multinational affiliation and mixed partner flags separately. A known developed partner is sufficient for North–South. Classify as unknown where an unresolved affiliation or foreign development group prevents a definitive domestic or South–South assignment.
- Use OpenAlex’s unique `first` position in the recorded byline. An explicit focal affiliation establishes inclusive local status. A known foreign affiliation is enough to exclude exclusively local status; a positive exclusively local label requires adequate coverage. Preserve unknowns as null and exclude them from the corresponding known-status denominator. [OpenAlex authorship fields](https://help.openalex.org/data/authorships/)

## Validation and analysis

Deduplicate by OpenAlex ID and inspect shared DOIs before treating them as duplicates. Reconcile extracted work-level records with individual annual aggregate counts, check missing affiliations and truncated authorship lists, and check a stratified sample against publisher or proceedings records where possible. Use CSET's public datasets to validate directional trends and partnership patterns within comparable years and definitions. Track differences in topic classification, coverage, and counting. [Country AI Activity Metrics](https://doi.org/10.5281/zenodo.13984221) · [Cross-Border Tech Research Metrics](https://doi.org/10.5281/zenodo.14058168)

Compare early and recent periods, report effect sizes and uncertainty, and explore specialization–leadership associations with Spearman correlations. Treat convergence and adjusted regional comparisons as exploratory. Country-year observations repeat countries, and region has only twelve country units of support. Report the effect of alternative AI definitions, fractional counts, first-author rules, missing affiliations, excluding 2024, articles only and leaving one country out.

## Preflight and budget

Set a strict spending ceiling of $0. Use a free, authenticated OpenAlex key with a zero prepaid balance. Check the live budget before data calls, leave a $0.01 reserve, and use grouped counts and up to 100 records per publication request. Cache successful results, keep a UTC timestamp for each response, and use resumable cursor paging for the work-level run. Record the union size, requests, estimated duration and storage before starting the work-level run. Stop before the reserve and resume following the daily reset at 00:00 UTC (01:00 in Lagos). If the free API becomes insufficient, evaluate the anonymous quarterly snapshot or other free data against available local storage. [OpenAlex authentication and limits](https://help.openalex.org/api/authentication/) · [Free snapshot](https://help.openalex.org/access/snapshot/)
