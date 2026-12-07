# Data licenses

Source code is MIT-licensed (see [LICENSE](LICENSE)). Data files carry the licenses below.

| Files | License | Why |
|---|---|---|
| `data/raw/osm/`, `data/processed/osm_mcdonalds_clean.csv`, `data/processed/osm_mcdonalds_with_county.csv`, `data/integrated/il_county_integrated.csv`, `results/` (counts and maps built from OSM) | [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/) | Contains or is derived from OpenStreetMap. ODbL requires attribution and that a publicly shared derived database stays under ODbL (share-alike). |
| `data/raw/census/`, `data/processed/census_county_clean.csv` | Public domain (U.S. Government work, 17 U.S.C. § 105) | ACS data from the Census Data API |
| `data/raw/cbp/`, `data/processed/cbp_county_clean.csv` | Public domain | Census County Business Patterns |
| `data/raw/tiger/` | Public domain | Census TIGER/Line |
| `data/raw/usda/`, `data/processed/usda_*.csv` | Public domain | USDA Economic Research Service |

## Required attributions

- **OpenStreetMap:** © OpenStreetMap contributors. Data available under the Open Database License,
  https://www.openstreetmap.org/copyright. Retrieved through the ohsome API by HeiGIT (Heidelberg Institute for
  Geoinformation Technology), https://api.ohsome.org.
- **Census Data API:** This product uses the Census Bureau Data API but is not endorsed or certified by the
  Census Bureau.
- **USDA ERS:** U.S. Department of Agriculture, Economic Research Service. 2019 Large Retailer Access Map
  (formerly Food Access Research Atlas). Public domain; cited as requested by ERS.

The integrated table combines public-domain data with ODbL data, so the combined database is released under
ODbL 1.0. Public-domain inputs remain public domain on their own.

"McDonald's" is a trademark of McDonald's Corporation. This project is not affiliated with or endorsed by
McDonald's; the name is used only to identify the restaurants being counted.
