# Pre-integration quality: County Business Patterns 2023 (`data/raw/cbp/cbp_2023_illinois.csv`)

Rows: 34,787 (34,523 county rows + 264 statewide "999" rows for businesses with no fixed county).
Grain: one row per county x NAICS industry code.

## Completeness
- Counties present: **102** of 102.
- Industries used by this project:

| naics | industry | counties_with_row | establishments |
|---|---|---|---|
| 722513 | Limited-service restaurants | 94 | 10615 |
| 722511 | Full-service restaurants | 98 | 9920 |
| 7225// | Restaurants and other eating places | 102 | 23334 |
| 722/// | Food services and drinking places | 102 | 28496 |

- 8 counties have **no row** for NAICS 722513 (`003, 047, 059, 069, 151, 153, 155, 175`). CBP leaves out a row when a county
  has no establishments, and (see the hierarchy check) also leaves out some small cells. In 3 of these counties
  7225 equals the sum of its other children, so the value is a true zero; in the other 5 it is
  between 0 and the unexplained gap. **Cleaning:** fill with 0 (lower bound), store an upper bound, keep a flag.
- Establishment counts (`est`) are never suppressed. Size classes are suppressed (`N`) in
  94 of 94 limited-service rows; we do not use them.
- The 264 statewide rows (`fipscty = 999`) cannot be joined to a county and are dropped.

## Consistency
- Duplicate (county, NAICS) keys: 0. County codes that are not 3 digits: 0.
- NAICS hierarchy: 7225 equals 722511 + 722513 + 722514 + 722515 in all but **52** counties,
  where the parent is larger by 1 to 4. CBP omits some small child rows; 7225 itself is present everywhere.
- FIPS is split into `fipstate` + `fipscty`; cleaning joins them into the 5-digit `county_fips`.
- Rolled-up NAICS codes use `/` and `-` (`7225//`, `------`); cleaning keeps only the codes it needs.

## Accuracy
- Non-numeric establishment counts: 0; negative counts: 0.
- Employment noise flags for 722513 (G low, H moderate, J high): {'G': 71, 'H': 20, 'J': 3}. We use
  establishment counts, which are not noise-infused.
- CBP counts establishments with paid employees but cannot tell brands apart, so it is a benchmark for OSM,
  not a McDonald's count.

## Timeliness
- Pay period including **March 12, 2023** (released 2025): about 3 years before the OSM snapshot (July 2026),
  within the ACS 2020-2024 period.

## Integration feasibility
`fipstate` + `fipscty` gives the same 5-digit county FIPS used by ACS, USDA and TIGER. After keeping one NAICS code
there is one row per county, so a one-to-one join works.
