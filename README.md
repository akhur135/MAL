# McDonald's, Income, and Food Access Across Illinois Counties

IS 477 Data Management, Curation & Reproducibility (Fall 2026), final project. An end-to-end, reproducible data
curation pipeline that integrates four public sources (OpenStreetMap, the American Community Survey, the USDA
Food Access Research Atlas and County Business Patterns) at the Illinois county level.

**Quick start:** `pip install -r requirements.txt && snakemake --cores 1` (details in [Reproducing](#reproducing)).

## Contributors

- Elizabeth Abraham (OpenStreetMap data lead)
- Anishka Khurana (Census ACS data lead)
- Mahitha Pamulapati (USDA and County Business Patterns data lead)

A detailed contribution statement is at the end of this report ([Contributions](#contributions)).

## Summary

McDonald's is the largest restaurant chain in the United States and one of the few businesses found in big
cities, suburbs and small farm towns alike. Because it is so widespread, where its restaurants are (and are not)
says something about how food retail is spread across places with different incomes and population sizes. Public
health research often asks whether fast food is concentrated in lower-income areas or in "food deserts", places
where people live far from a supermarket. We study this question for the 102 counties of Illinois.

**Research questions.** How does the distribution of McDonald's restaurants across Illinois counties relate to
household income, population, and access to grocery stores?
1. Do higher-income counties have more or fewer McDonald's per capita than lower-income counties?
2. How does the number of McDonald's vary with county population?
3. Is McDonald's density related to the share of residents with low supermarket access?
4. Do urban and rural counties differ?
5. *(added for the final release)* How complete is OpenStreetMap, and what share of all fast-food
   (limited-service) restaurants does McDonald's make up in different kinds of counties?

**Approach.** The project is first a data curation exercise. Each source is downloaded by its own script and
verified with SHA-256 checksums, profiled for accuracy, completeness, timeliness and consistency, then cleaned
with operations that each address a documented problem. The four sources describe different things at different
grains: restaurant points (OSM), counties (ACS, CBP) and 2010 census tracts (USDA). We place each restaurant in a
county with a spatial join against TIGER/Line 2024 boundaries, aggregate tracts to counties, and join everything
on the 5-digit county FIPS code, with one-to-one validation. A Snakemake workflow of 17 single-purpose steps
reproduces every number in this report from the committed raw data.

**Data curation results.** 864 raw OSM features became 829 restaurants after removing 34 non-restaurants
(PlayPlace playgrounds, Ronald McDonald Houses, closed locations, a sign and a camera) and merging one duplicate.
652 lie in Illinois; 177 in neighbouring states were removed by the spatial join and logged. Every county matched
exactly one row in each of the other three sources, and county names, joined only by FIPS, agree in 102 of 102
cases. As an independent accuracy check, county McDonald's counts from OSM track the Census Bureau's official
count of limited-service restaurants closely (Spearman ρ = 0.93), which suggests the volunteer map is not patchy.

**Findings.** Illinois has about 5.1 McDonald's per 100,000 residents. Restaurant *counts* follow population
almost perfectly (ρ = 0.93), but the *rate* per resident barely changes with county size, income or low supermarket
access when every county counts equally (all |ρ| < 0.17, none significant). Pooled by population, however, the
highest-income quartile has 4.8 McDonald's per 100,000 residents against 6.5 in the lowest quartile, and a Poisson
model estimates about 17-21% fewer restaurants per resident when county income doubles. A first model also linked
low supermarket access to more McDonald's, but that result disappeared when Cook County was excluded, so we do not
report it as a finding. The clearest pattern is market share: McDonald's makes up 9.8% of limited-service restaurants
in rural counties but only 5.9% in urban ones, because rural counties have fewer competing chains. 17 small rural
counties have no McDonald's at all. All results are county-level associations from a 2026 map, 2020-2024
demographics and 2019 food access data; they do not show causes or describe individuals.

## Data profile

All raw files are committed in [`data/raw/`](data/raw/) and listed with their URL, retrieval time, size and SHA-256
checksum in [`data/raw/manifest.json`](data/raw/manifest.json). Every column used is defined in the data dictionary,
[`docs/data_dictionary.md`](docs/data_dictionary.md).

### 1. McDonald's locations: OpenStreetMap (via the ohsome API)

- **File:** [`data/raw/osm/mcdonalds_il_ohsome.geojson`](data/raw/osm/mcdonalds_il_ohsome.geojson) (GeoJSON, 1 MB,
  864 features: 642 ways, 221 nodes, 1 relation). Acquired by
  [`scripts/acquire/acquire_osm.py`](scripts/acquire/acquire_osm.py).
- **Content:** every OSM feature in a bounding box around Illinois that has the McDonald's Wikidata brand id
  (`brand:wikidata=Q38076`), the McDonald's brand tag, or a common spelling of the name. Each feature carries its
  geometry, all tags (amenity, address, drive-through, opening hours) and edit metadata (last edit time, version).
  Mapper usernames were deliberately not requested.
- **Provenance:** OpenStreetMap is a volunteer-built map. We query the ohsome API (HeiGIT, Heidelberg University)
  pinned to the snapshot of **2026-07-27T09:00Z**, so a re-download returns the same records. The plan named the
  Overpass API, but its public servers were overloaded in November 2026 (see [Challenges](#challenges)).
- **Role:** the outcome variable, restaurants per county (all questions).
- **Ethics and legal:** © OpenStreetMap contributors, Open Database License (ODbL) 1.0. ODbL requires attribution and
  share-alike for derived databases, so the restaurant tables and the integrated table are released under ODbL
  ([`DATA_LICENSE.md`](DATA_LICENSE.md)). We sent a single request with an identifying User-Agent, in line with the
  ohsome usage policy. Restaurants are businesses, not people, so there is no personal data.

### 2. Population and income: American Community Survey 2020-2024 5-year estimates

- **File:** [`data/raw/census/acs5_2024_il_county.json`](data/raw/census/acs5_2024_il_county.json) (JSON array of
  arrays, 102 counties). Acquired by [`scripts/acquire/acquire_census_acs.py`](scripts/acquire/acquire_census_acs.py)
  from the Census Data API.
- **Content:** total population (`B01003_001E`) and median household income in 2024 dollars (`B19013_001E`), each
  with its 90% margin of error, plus county name and state/county FIPS codes.
- **Role:** the denominator for per-capita rates (Q1-Q5) and income for Q1.
- **Ethics and legal:** public domain (U.S. Government work). The API terms require the statement *"This product
  uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau."* A free API key is needed
  to re-download; it is read from the `CENSUS_API_KEY` environment variable and never written to the repository,
  the raw file or the manifest. ACS data are aggregated estimates with disclosure protection, so no individual can
  be identified.

### 3. Food access: USDA ERS 2019 Large Retailer Access Map (Food Access Research Atlas)

- **Files:** [`data/raw/usda/lram_2019.zip`](data/raw/usda/lram_2019.zip) (original national ZIP with an Excel workbook,
  9 MB) and [`data/raw/usda/lram_2019_illinois.csv`](data/raw/usda/lram_2019_illinois.csv) (the 3,115 Illinois tracts,
  all 147 columns, unchanged). Acquired by [`scripts/acquire/acquire_usda_fara.py`](scripts/acquire/acquire_usda_fara.py).
- **Content:** one row per 2010 census tract with 2010 population, an urban flag, low-income and low-access flags,
  and counts of people living more than 1 mile (urban tracts) or 10 miles (rural tracts) from a supermarket or large
  grocery store in 2019. ERS renamed the atlas the "Large Retailer Access Map" in 2021; the data are the same.
- **Role:** share of residents with low supermarket access (Q3) and the urban/rural classification (Q4).
- **Ethics and legal:** public domain (USDA). Counts are modelled from 1/2-km grid cells, not surveys of people.

### 4. Restaurant establishments: County Business Patterns 2023 (new for the final release)

- **File:** [`data/raw/cbp/cbp_2023_illinois.csv`](data/raw/cbp/cbp_2023_illinois.csv) (34,787 Illinois rows of the
  national county file, unchanged). The 13 MB national ZIP is kept in the git-ignored `data/cache/` and
  downloaded again only if the extract is missing; its checksum is in the manifest.
  Acquired by [`scripts/acquire/acquire_cbp.py`](scripts/acquire/acquire_cbp.py) from the Census Bureau's public
  file server (no key needed).
- **Content:** one row per county and NAICS industry code with the number of establishments with paid employees
  (pay period including March 12, 2023), employment and payroll. We use NAICS 722513 *Limited-Service Restaurants*
  (the industry McDonald's belongs to), 722511 *Full-Service Restaurants* and the parent 7225.
- **Role:** CBP counts businesses but cannot tell brands apart. It gives an official benchmark to check how complete
  the OSM counts are (accuracy), and a denominator for McDonald's share of all fast-food restaurants (Q5).
- **Ethics and legal:** public domain. The Census Bureau suppresses small cells to protect businesses' confidential
  data; we keep that suppression and use bounds rather than trying to reconstruct hidden values.

### Supporting geography: TIGER/Line 2024 counties

[`data/raw/tiger/il_counties_2024.geojson`](data/raw/tiger/il_counties_2024.geojson) holds the 102 Illinois county
polygons with FIPS codes and land area (public domain). It is the authoritative county list (the "spine" of the
integration), the polygon layer for the spatial join and the base of the maps. The 80 MB national ZIP is
downloaded to `data/cache/` (git-ignored, over GitHub's 50 MB limit) only if the Illinois file is missing; its
checksum is recorded in the manifest.

### How the datasets link

| Source | Grain | Link to the county key |
|---|---|---|
| OSM | restaurant (point) | spatial join of coordinates to TIGER polygons, then counted |
| ACS | county | `state` + `county` = 5-digit FIPS |
| USDA | 2010 census tract | first 5 digits of the 11-digit tract id, aggregated by sum |
| CBP | county x industry | `fipstate` + `fipscty`, filtered to one industry |
| TIGER | county | `GEOID` (the spine) |

### Storage and organization

The project uses file-based storage with a layered, relational design: every table has a defined grain and key
(`osm_uid`, `tract_fips`, `county_fips`). Raw data keep their original formats (GeoJSON, JSON, ZIP/XLSX, CSV);
processed and integrated tables are tidy CSV.

```
data/raw/          unmodified downloads + manifest.json (URL, time, size, SHA-256)
data/processed/    cleaned single-source tables: <source>_<grain>_clean.csv
data/integrated/   il_county_integrated.csv (one row per county, 40 columns)
scripts/           acquire/ quality/ clean/ integrate/ analysis/ (one script per step and source)
reports/acquisition/  checksum verification / download log for each source
reports/quality/   pre- and post-integration quality reports and cleaning/integration logs
results/           tables/ and figures/
docs/              data dictionary and workflow diagram
metadata/          dataset.jsonld (DCAT metadata)
```

Raw files are named `<source>_<year>_<geography>.<ext>`. This repository follows the **USGS Science Data Lifecycle
Model**: *Plan* ([ProjectPlan.md](ProjectPlan.md)), *Acquire* (`scripts/acquire/`), *Process* (quality, cleaning,
integration), *Analyze* (`scripts/analysis/`), *Preserve* (frozen raw snapshot, checksums, GitHub release) and
*Publish/Share* (public repository with metadata), with the cross-cutting *Describe* (data dictionary, metadata),
*Manage Quality* (quality reports) and *Backup & Secure* (Git) activities.

## Data quality

Each source was assessed before integration by its own script, and the integrated table was assessed again
afterwards. Reports: [OSM](reports/quality/pre_osm.md), [ACS](reports/quality/pre_census.md),
[USDA](reports/quality/pre_usda.md), [CBP](reports/quality/pre_cbp.md),
[post-integration](reports/quality/post_integration.md) (scripts in [`scripts/quality/`](scripts/quality/); metrics
also saved as JSON).

**Accuracy.** In OSM, 34 of 864 features are not operating restaurants: 23 PlayPlace playgrounds mapped separately,
7 Ronald McDonald Houses, 2 closed restaurants, a sign and a camera. Because the download is a rectangle, it also
contains restaurants in Missouri, Iowa, Indiana, Kentucky and Wisconsin. ACS values are estimates: we computed
coefficients of variation for income (median 3.4%, maximum 13.7% in Hardin County), so every county is under the
usual 15% "use with caution" threshold. USDA passed every logical check (no low-access count above the tract
population, all flags 0/1, no negative values), and our rebuilt 1-mile/10-mile measure equals ERS's own `LAPOP1_10`
in all 1,685 tracts where both exist. In CBP, no establishment counts are missing or negative. After integration,
three independent checks support accuracy: (1) the address `addr:state` tag agrees with the spatial join for 724 of
725 tagged restaurants; (2) all 102 restaurants with a "Chicago" address fall in Cook County; (3) county counts from
OSM correlate with CBP limited-service establishments at ρ = 0.93 ([figure](results/figures/osm_vs_cbp_limited_service.png)),
no county has more McDonald's than CBP's upper bound for fast-food restaurants, and no county has fewer than half the
McDonald's expected from its limited-service count.

**Completeness.** All coordinates are present; address fields are 82-88% complete, which is why counties are
assigned spatially rather than from addresses (104 restaurants have no state tag). ACS has all 102 counties and no
missing estimates (population margins of error are blank by design, since county totals are controlled to official
estimates). USDA covers all 102 counties but 3,115 of the expected 3,123 tracts, and low-access counts are blank in
38.5% (1-mile) and 91.5% (10-mile) of tracts; the blanks occur only in tracts that ERS did *not* flag as low access.
CBP has all 102 counties but omits the limited-service row in 8 counties; a hierarchy check (7225 versus the sum of
its children) shows that 3 are true zeros and 5 are suppressed small cells. After integration there are 102 rows,
no missing values in any key column, and no restaurant lost without a log entry.

**Timeliness.** The sources describe different years: OSM is a July 2026 snapshot, ACS pools 2020-2024, CBP is March
2023, and USDA uses 2019 store lists with 2010 population, making it the weakest link. 99.8% of OSM restaurants were
edited in the last three years, but this reflects a bulk brand-tag edit, not re-surveys; only 14% carry a
`check_date`. Because Illinois county boundaries and FIPS codes have not changed since 2010, the county is the one
geography all sources share, which is why we integrate there. The post-integration report flags 8 counties whose
population changed by more than 15% between 2010 and the ACS (Alexander fell 41%), where USDA shares are least current.

**Consistency.** No duplicate keys in any source. Formats differ: ACS returns numbers as text, USDA tract ids can lose
leading zeros, CBP splits FIPS into two columns and uses `/` and `-` for rolled-up industry codes, and county names
come in three styles ("Champaign", "Champaign County", "Champaign County, Illinois"), so names are not a safe key.
OSM had one restaurant mapped twice (a point and a building outline) and postcode formats mixed 5-digit and ZIP+4.
In CBP, the parent code 7225 exceeds the sum of its children in 52 counties by 1-4 establishments, which revealed
the suppression described above.

**Integration feasibility and success.** Every source either carries the county FIPS or can be placed in a county,
and county boundaries are stable, so a one-to-one join on `county_fips` is feasible. The integration log
([`integration_log.md`](reports/quality/integration_log.md)) shows 102/102 matches for ACS, USDA and CBP, no keys
outside the spine and no duplicates. Since we joined by code, the fact that names agree across sources in 102 of
102 counties is independent evidence that the join is correct.

## Data cleaning

Each source has one cleaning script in [`scripts/clean/`](scripts/clean/). Every operation responds to an issue in
the quality reports, and every dropped or changed record is logged.

**OSM** ([`clean_osm.py`](scripts/clean/clean_osm.py), log: [`clean_osm_log.csv`](reports/quality/clean_osm_log.csv)).
(1) *Filter non-restaurants* (accuracy): rules in [`osm_utils.py`](scripts/osm_utils.py) classify each feature, and the
34 that are playgrounds, charities, closed or other objects are dropped with a reason. (2) *Drop features without
coordinates and duplicate ids* (completeness, consistency): none found, but the checks stay in the workflow.
(3) *Merge near-duplicates* (consistency): features under 50 m apart, or under 150 m apart with the same normalised
street address, are merged, keeping the record with the most tags; one pair was merged, giving 829 restaurants.
(4) *Standardise* names to "McDonald's", states to `IL`, postcodes to 5 digits (consistency).
Then [`assign_counties.py`](scripts/integrate/assign_counties.py) places each restaurant in a county with a
point-in-polygon join in an equal-area projection; the 177 outside Illinois are logged in
[`assign_counties_log.csv`](reports/quality/assign_counties_log.csv). An earlier 1 km "nearest county" fallback was
removed after the address cross-check showed it wrongly pulled in 4 out-of-state restaurants.

**ACS** ([`clean_census.py`](scripts/clean/clean_census.py)). (1) Cast text to numbers (consistency). (2) Replace
Census annotation codes such as -666666666 with missing values (accuracy; these appeared in the population margins of
error). (3) Build the zero-padded 5-digit FIPS key (consistency). (4) Strip "County, Illinois" to get a bare name for
cross-source checks (consistency). (5) Add the income coefficient of variation and a reliability flag (accuracy).

**USDA** ([`clean_usda.py`](scripts/clean/clean_usda.py), logs: [`clean_usda_blanks.json`](reports/quality/clean_usda_blanks.json),
[`clean_usda_crosscheck.txt`](reports/quality/clean_usda_crosscheck.txt)). (1) Zero-pad tract ids to 11 digits and
derive the county FIPS (consistency). (2) Cast flags and counts to numbers (consistency). (3) *Blank low-access counts*
(completeness): under the ERS rule a tract is flagged when 500 or more people, or 33% or more, live beyond the
distance, so an unflagged tract with a blank has between 0 and min(499, 33% of population) low-access residents. We
fill blanks with 0 (lower bound, main measure) and keep the upper bound in `*_upper` columns for sensitivity checks,
rather than guessing a value. (4) Build the 1-mile urban / 10-mile rural measure and cross-check it against ERS (zero
differences). (5) Aggregate to counties by *summing counts* and then computing percentages, never averaging tract
percentages, which would give small tracts too much weight.

**CBP** ([`clean_cbp.py`](scripts/clean/clean_cbp.py)). (1) Drop the 264 statewide "999" rows, which have no county.
(2) Keep NAICS 722513, 722511 and 7225 and drop other rolled-up codes (consistency). (3) Join `fipstate` and `fipscty`
into the 5-digit FIPS (consistency). (4) Pivot to one row per county and cast to integers. (5) *Missing industry rows*
(completeness): fill with 0 as a lower bound, store an upper bound equal to the 7225 establishments not explained by
the other children, and flag every filled value (`cbp_limited_service_missing`). This follows the same
"bound, don't guess" principle as the USDA blanks.

**Integration** ([`integrate_county.py`](scripts/integrate/integrate_county.py)). The 102 TIGER counties are the spine;
restaurant counts, ACS, USDA and CBP are left-joined on `county_fips` with pandas `validate="one_to_one"` and match
indicators, so any unmatched or duplicated key would stop the workflow. Counties without restaurants get a count of
0 (a true zero, not missing). Derived measures: restaurants per 100,000 residents and per 1,000 square miles,
population density, income quartile, urban/rural status (urban if at least 50% of the 2010 population lives in USDA
urban tracts), McDonald's share of limited-service restaurants and the 2010-to-ACS population change. The integration
schema is the "How the datasets link" table above; the workflow diagram is [`docs/workflow_rulegraph.png`](docs/workflow_rulegraph.png).

## Findings

Analysis script: [`scripts/analysis/analyze_county.py`](scripts/analysis/analyze_county.py). Tables:
[`correlations.csv`](results/tables/correlations.csv) (Spearman ρ with bootstrap 95% confidence intervals),
[`summary_by_group.csv`](results/tables/summary_by_group.csv), [`regression_poisson.csv`](results/tables/regression_poisson.csv),
[`key_numbers.json`](results/tables/key_numbers.json).

![County maps of McDonald's per 100,000 residents and McDonald's share of limited-service restaurants](results/figures/map_mcd_per_100k.png)

**Overall.** 652 McDonald's serve Illinois's 12.7 million residents, **5.14 per 100,000** statewide (median county
6.05). Cook County has the most (214) but one of the lower rates (4.13 per 100,000). The highest rates are in small
southern and central counties such as Edwards (16.5) and Brown (15.8), where a single restaurant serves about 6,000
people. **17 counties have none**, all rural and none above 17,300 residents.

**Q2 Population.** Counts follow population closely (ρ = 0.93, 95% CI 0.88-0.96), but the rate per resident does
not (ρ = 0.12, CI -0.11 to 0.34): bigger counties have proportionally more restaurants, not disproportionately more.

**Q1 Income.** When each county counts once, the rate is unrelated to income (ρ = -0.05, CI -0.24 to 0.15). When
residents are pooled, the highest-income quartile has **4.84** McDonald's per 100,000 against **6.54** in the
lowest. A Poisson model with a population offset, controlling for low access and urban status, gives a rate ratio of
0.72 per log-unit of income (95% CI 0.58-0.88), about **21% fewer McDonald's per resident when income doubles**, and
0.77 (17% fewer) without Cook. The two views differ because the model weights large counties, and the large,
high-income collar counties (DuPage, Lake, Will) have below-average rates
([scatter](results/figures/mcd_per_100k_vs_income.png)).

**Q3 Low supermarket access.** No relationship across counties (ρ = -0.05; with the upper-bound measure -0.04). The
Poisson model first suggested 10% more McDonald's per 10 points of low-access residents, but excluding Cook County
made it vanish (rate ratio 1.00, CI 0.96-1.04), so it reflects one influential county, not a statewide pattern. Among
counties over 20,000 people, those with more residents in low-income, low-access tracts have slightly higher rates
(ρ = 0.29, CI 0.01-0.53), a weak result that should be read with caution given multiple tests
([scatter](results/figures/mcd_per_100k_vs_low_access.png)).

**Q4 Urban and rural.** Median rates are almost identical (urban 6.06, rural 5.99 per 100,000;
[boxplot](results/figures/mcd_per_100k_urban_rural.png)), but all 17 counties with no McDonald's are rural.

**Q5 OSM completeness and market share.** OSM counts track official limited-service counts (ρ = 0.93), and McDonald's
is **6.1%** of Illinois's 10,615 limited-service restaurants. Its share is much larger in rural counties (**9.8%**)
than urban ones (**5.9%**) and in the lowest income quartile (9.2%) than the highest (5.6%): in small towns, McDonald's
is often one of only a few fast-food options, while in metro areas it competes with many chains.

All results are associations among 102 counties and do not imply causation or describe individual behaviour.

## Future work

**Lessons learned.** The most useful habit was treating every surprising number as a data quality question before
treating it as a finding. The address cross-check found a bug in our spatial join; the ERS flag rule explained the
USDA blanks; the NAICS hierarchy check revealed CBP suppression that the documentation mentions only briefly; and the
Cook County sensitivity check stopped us from reporting a food-access effect that came from one county. Checks that
compare two sources, or two parts of one source, found more problems than single-column profiling. A second lesson is
that freezing raw data with checksums matters most for crowd-sourced data: OSM changes daily, so without the pinned
ohsome snapshot our counts could not be reproduced. Third, choosing a common grain early (the county, because it is
the only geography stable from 2010 to 2026) saved a great deal of work later. Finally, bounding unknown values
(USDA blanks, CBP suppression) instead of imputing them kept the cleaning honest and gave us built-in sensitivity
analyses.

**Better validation of OSM.** CBP shows that OSM counts move with official counts, but it cannot confirm individual
restaurants. A next step is a stratified manual audit: sample restaurants in urban and rural counties and check them
against the McDonald's restaurant locator and street imagery, to estimate the rate of missing and closed restaurants.
The CBP ratio already identifies where to look first, such as Cook County, which has about 75% of the McDonald's its
fast-food count would predict.

**Finer geography.** County averages hide large differences inside counties: Cook includes both Chicago's South Side
and wealthy northern suburbs. Integrating at the census-tract level, with tract-level ACS data and the USDA tract
measures we already clean, would test the questions where food deserts actually occur. This requires crosswalking 2010
USDA tracts to 2020 tracts (the Census relationship files make this possible) and dealing with much larger ACS margins
of error.

**Up-to-date food access.** The USDA data describe 2019 stores and 2010 population. Rebuilding a simple access
measure from current OSM supermarket locations and 2020 block populations would remove the largest timeliness gap
and could be compared with the USDA measure as a validation.

**Broader scope.** The same pipeline could cover other chains (Subway, Dollar General) through other Wikidata brand
ids, other states, or change over time using ohsome's historical snapshots, turning a snapshot into a panel. Rural
classification could be compared with USDA Rural-Urban Continuum Codes. The analysis could also move from rank
correlations to spatial models that account for neighbouring counties, since people cross county lines to eat.

**Automated checks.** The quality checks currently write reports that a person reads. Turning the key ones (102
rows, one-to-one joins, checksums, no source conflicts) into assertions that fail the workflow, and running the
workflow automatically on every push with GitHub Actions, would catch regressions such as a changed source file
or a broken dependency before a release.

**Publishing.** A versioned archive with a DOI (for example via Zenodo's GitHub integration) and a DataCite record would
make the dataset easier to cite than a release URL.

## Challenges

**Overpass was unusable.** The plan relied on the public Overpass API, but in November 2026 its servers were
overloaded and refused our requests. We moved to the ohsome API, which serves the same OSM data from a dated
snapshot. This turned a problem into an improvement: pinning the snapshot makes the download reproducible.

**Deciding what counts as a restaurant.** Searching OSM for "McDonald's" returned playgrounds, charities, signs, a
camera and closed locations, and some restaurants were mapped twice. We wrote explicit, documented rules and logged a
reason for every excluded or merged feature instead of hand-editing the data.

**Out-of-state restaurants and a faulty fix.** The rectangle around Illinois includes parts of five other states. Our
first spatial join had a 1 km nearest-county fallback for points near the border; an independent comparison with
address tags showed that all four restaurants it caught were across the river or state line, so we removed it.

**Undocumented blanks and suppressed cells.** USDA low-access counts were blank in thousands of tracts with no
explanation in the file, and CBP silently omitted some industry rows. In both cases we used the publisher's own rules
(ERS flag thresholds, the NAICS hierarchy) to work out the range of possible values and kept lower and upper bounds.

**Different years and geographies.** The sources span 2010 to 2026 and three spatial grains. We integrated at the
county level, the only geography that is stable over the whole period, and flagged counties whose population changed
a lot since 2010.

**Small numbers and influential counties.** In counties of 4,000 to 6,000 people, one restaurant moves the rate by
16 to 25 points, and Cook County holds 41% of the state's residents. We used rank correlations, bootstrap intervals,
population-pooled rates and a model refit without Cook, and reported only results that held up.

**Census API key change.** Partway through the project the Census Data API began redirecting requests without a
key to an error page, which our first script read as an unexplained failure. We added a clear error message and
key instructions, kept the key in an environment variable, and made sure the committed raw data let anyone
re-run the workflow without a key. For CBP we chose the public flat file, which needs no key, for the same reason.

**Interpreting results that disagree.** Unweighted county correlations showed no income pattern, while
population-pooled rates and the count model did. Rather than pick the more interesting answer, we report both and
explain why they differ (large, high-income suburban counties dominate the pooled view).

**Reproducibility on a clean machine.** API keys, an 80 MB boundary file and changing OSM data could each break a
fresh run. We committed the raw snapshot with checksums, kept large national files out of Git with a script that
regenerates them, made the API key optional for re-running, used only relative paths, and tested the whole
workflow from a fresh clone.

## Reproducing

Requirements: Python 3.11 or newer and Git. No API key and no network access are needed to reproduce the results,
because the raw data are committed (all files are under 50 MB, so no Box storage is used).

```bash
git clone https://github.com/akhur135/MAL.git
cd MAL
git checkout final-project
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt      # or, for the exact versions used: pip install -r requirements-lock.txt
snakemake --cores 1 --forceall       # runs all 17 steps; alternative: bash run_all.sh
```

The workflow ([`Snakefile`](Snakefile), diagram: [`docs/workflow_rulegraph.png`](docs/workflow_rulegraph.png)) runs these
steps in order; [`run_all.sh`](run_all.sh) calls the same scripts in the same order:

1. **Acquire** ([`scripts/acquire/`](scripts/acquire/)): OSM, ACS, USDA, CBP, TIGER. Each script downloads its file
   only if it is missing; with the committed data it verifies the SHA-256 against
   [`manifest.json`](data/raw/manifest.json) and stops the workflow on a mismatch. The result is logged in
   [`reports/acquisition/`](reports/acquisition/). (The raw files are deliberately not Snakemake outputs, so
   `--forceall` can never delete the committed snapshot.)
2. **Pre-integration quality** ([`scripts/quality/profile_*.py`](scripts/quality/)): writes `reports/quality/pre_*.md`.
3. **Clean** ([`scripts/clean/`](scripts/clean/)): writes `data/processed/*_clean.csv` and logs.
4. **Integrate**: [`assign_counties.py`](scripts/integrate/assign_counties.py) (spatial join), then
   [`integrate_county.py`](scripts/integrate/integrate_county.py) writes
   [`data/integrated/il_county_integrated.csv`](data/integrated/il_county_integrated.csv).
5. **Post-integration quality** ([`assess_integrated.py`](scripts/quality/assess_integrated.py)).
6. **Analysis** ([`analyze_county.py`](scripts/analysis/analyze_county.py)): writes `results/tables/` and `results/figures/`.

The run takes under a minute and produces identical tables and figures each time (the bootstrap uses a fixed seed).

**Re-downloading from the sources (optional).** `bash run_all.sh --refresh` downloads everything again and updates
the manifest. This needs network access and a free Census API key
(https://api.census.gov/data/key_signup.html), set with `export CENSUS_API_KEY=your_key`. The OSM request is pinned
to the 2026-07-27 snapshot. Federal sources may revise files, in which case checksums will change.

**Metadata and documentation.** DCAT metadata (JSON-LD): [`metadata/dataset.jsonld`](metadata/dataset.jsonld). Data
dictionary: [`docs/data_dictionary.md`](docs/data_dictionary.md). Licenses: [`LICENSE`](LICENSE) (code, MIT) and
[`DATA_LICENSE.md`](DATA_LICENSE.md) (data: ODbL 1.0 for OSM-derived files, public domain for federal data).
Earlier milestones: [`ProjectPlan.md`](ProjectPlan.md), [`StatusReport.md`](StatusReport.md).

## References

**Data**
- OpenStreetMap contributors. (2026). *OpenStreetMap* [Data set, snapshot 2026-07-27]. Open Database License 1.0.
  https://www.openstreetmap.org. Retrieved via the ohsome API.
- Raifer, M., Troilo, R., Kowatsch, F., Auer, M., Loos, L., Marx, S., Przybill, K., Fendrich, S., Mocnik, F.-B., &
  Zipf, A. (2019). OSHDB: A framework for spatio-temporal analysis of OpenStreetMap history data. *Open Geospatial
  Data, Software and Standards, 4*(3). https://doi.org/10.1186/s40965-019-0061-3. ohsome API: HeiGIT,
  https://api.ohsome.org.
- U.S. Census Bureau. (2025). *American Community Survey 2020-2024 5-year estimates*, tables B01003 and B19013
  [Data set]. Census Data API. https://api.census.gov/data/2024/acs/acs5
- U.S. Census Bureau. (2025). *County Business Patterns: 2023* [Data set].
  https://www.census.gov/programs-surveys/cbp.html
- U.S. Census Bureau. (2024). *TIGER/Line Shapefiles: Counties, 2024* [Data set].
  https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html
- U.S. Department of Agriculture, Economic Research Service. (2021). *Food Access Research Atlas / Large Retailer
  Access Map, 2019 data* [Data set]. https://www.ers.usda.gov/data-products/food-access-research-atlas/
- Rhone, A., Ver Ploeg, M., Williams, R., & Breneman, V. (2019). *Understanding low-income and low-access census
  tracts across the nation: Subnational and subpopulation estimates of access to healthy food* (EIB-209). USDA ERS.
  https://doi.org/10.22004/ag.econ.289136

**Software**
- Python Software Foundation. *Python* (3.11+). https://www.python.org
- The pandas development team. *pandas*. https://doi.org/10.5281/zenodo.3509134
- Harris, C. R., et al. (2020). Array programming with NumPy. *Nature, 585*, 357-362.
- Jordahl, K., et al. *GeoPandas*. https://doi.org/10.5281/zenodo.3946761 (with Shapely, pyogrio and pyproj)
- Virtanen, P., et al. (2020). SciPy 1.0. *Nature Methods, 17*, 261-272.
- Seabold, S., & Perktold, J. (2010). statsmodels: Econometric and statistical modeling with Python. *Proc. 9th
  Python in Science Conference*.
- Hunter, J. D. (2007). Matplotlib: A 2D graphics environment. *Computing in Science & Engineering, 9*(3), 90-95.
- Mölder, F., et al. (2021). Sustainable data analysis with Snakemake. *F1000Research, 10*, 33.
- Requests (Python HTTP library), https://requests.readthedocs.io; openpyxl, https://openpyxl.readthedocs.io;
  Graphviz (workflow diagram), https://graphviz.org.
- Exact package versions: [`requirements-lock.txt`](requirements-lock.txt).

**Methods and standards**
- U.S. Geological Survey. Science Data Lifecycle Model. https://www.usgs.gov/data-management/data-lifecycle
- W3C. (2024). *Data Catalog Vocabulary (DCAT) Version 3*. https://www.w3.org/TR/vocab-dcat-3/
- Wilkinson, M. D., et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship.
  *Scientific Data, 3*, 160018.

## Contributions

| Member | Contributions |
|---|---|
| Elizabeth Abraham | OSM acquisition via ohsome ([`acquire_osm.py`](scripts/acquire/acquire_osm.py)), OSM profiling and cleaning ([`profile_osm.py`](scripts/quality/profile_osm.py), [`clean_osm.py`](scripts/clean/clean_osm.py), [`osm_utils.py`](scripts/osm_utils.py)), TIGER acquisition and the spatial join ([`assign_counties.py`](scripts/integrate/assign_counties.py)); project plan; status report section |
| Anishka Khurana | ACS variable selection and acquisition ([`acquire_census_acs.py`](scripts/acquire/acquire_census_acs.py)), ACS profiling and reliability analysis ([`profile_census.py`](scripts/quality/profile_census.py)), cleaning ([`clean_census.py`](scripts/clean/clean_census.py)); repository owner; status report section |
| Mahitha Pamulapati | USDA acquisition, profiling and cleaning ([`acquire_usda_fara.py`](scripts/acquire/acquire_usda_fara.py), [`profile_usda.py`](scripts/quality/profile_usda.py), [`clean_usda.py`](scripts/clean/clean_usda.py)) and the urban/rural rule; CBP acquisition, profiling and cleaning ([`acquire_cbp.py`](scripts/acquire/acquire_cbp.py), [`profile_cbp.py`](scripts/quality/profile_cbp.py), [`clean_cbp.py`](scripts/clean/clean_cbp.py)); final analysis and maps ([`analyze_county.py`](scripts/analysis/analyze_county.py)); metadata, licenses and this report; project-plan and status-report releases |
| All | Integration ([`integrate_county.py`](scripts/integrate/integrate_county.py)), post-integration assessment ([`assess_integrated.py`](scripts/quality/assess_integrated.py)), workflow ([`Snakefile`](Snakefile), [`run_all.sh`](run_all.sh)), review of all reports |

Anishka Khurana: For the final release I reviewed the ACS income and population findings in the final report and checked the income results against the ACS reliability flags.

Elizabeth Abraham: For the final release I reviewed the open street map cleaning and spatial join results in the final report and checked the county maps against the OSM restaurant counts.
