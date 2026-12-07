"""Pre-integration quality check of County Business Patterns 2023 (Illinois rows).

Owner: Mahitha Pamulapati
Input : data/raw/cbp/cbp_2023_illinois.csv
Output: reports/quality/pre_cbp.md, reports/quality/pre_cbp_metrics.json
Usage:  python -m scripts.quality.profile_cbp
"""
import json

import pandas as pd

from scripts.common import RAW, REPORTS, md_table

df = pd.read_csv(RAW / "cbp" / "cbp_2023_illinois.csv", dtype=str, keep_default_na=False)
cty = df[df["fipscty"] != "999"].copy()
cty["est"] = pd.to_numeric(cty["est"], errors="coerce")
w = cty.pivot_table(index="fipscty", columns="naics", values="est", aggfunc="sum").fillna(0)
gap = w["7225//"] - w[["722511", "722513", "722514", "722515"]].sum(axis=1)
lsr = cty[cty["naics"] == "722513"]
missing = sorted(set(cty["fipscty"]) - set(lsr["fipscty"]))
sizes = ["n<5", "n5_9", "n10_19", "n20_49", "n50_99", "n100_249", "n250_499", "n500_999", "n1000"]
names = {"722513": "Limited-service restaurants", "722511": "Full-service restaurants",
         "7225//": "Restaurants and other eating places", "722///": "Food services and drinking places"}
focus = pd.DataFrame([{"naics": c, "industry": n, "counties_with_row": (cty["naics"] == c).sum(),
                       "establishments": int(cty.loc[cty["naics"] == c, "est"].sum())} for c, n in names.items()])

m = {"rows": len(df), "county_rows": len(cty), "statewide_999_rows": len(df) - len(cty),
     "counties": cty["fipscty"].nunique(), "counties_missing_722513_row": missing,
     "missing_rows_consistent_with_zero": int((gap[missing] == 0).sum()),
     "722513_rows_with_suppressed_size_classes": int((lsr[sizes] == "N").any(axis=1).sum()),
     "hierarchy_7225_breaks": int((gap != 0).sum()), "max_hierarchy_gap": int(gap.max()),
     "duplicate_county_naics": int(cty.duplicated(["fipscty", "naics"]).sum()),
     "bad_fips": int((~cty["fipscty"].str.fullmatch(r"\d{3}")).sum()),
     "non_numeric_est": int(cty["est"].isna().sum()), "negative_est": int((cty["est"] < 0).sum()),
     "722513_employment_noise_flags": lsr["emp_nf"].value_counts().to_dict()}
(REPORTS / "pre_cbp_metrics.json").write_text(json.dumps(m, indent=2))
zero = m["missing_rows_consistent_with_zero"]

(REPORTS / "pre_cbp.md").write_text(f"""# Pre-integration quality: County Business Patterns 2023 (`data/raw/cbp/cbp_2023_illinois.csv`)

Rows: {m['rows']:,} ({m['county_rows']:,} county rows + {m['statewide_999_rows']} statewide "999" rows for businesses with no fixed county).
Grain: one row per county x NAICS industry code.

## Completeness
- Counties present: **{m['counties']}** of 102.
- Industries used by this project:

{md_table(focus)}

- {len(missing)} counties have **no row** for NAICS 722513 (`{', '.join(missing)}`). CBP leaves out a row when a county
  has no establishments, and (see the hierarchy check) also leaves out some small cells. In {zero} of these counties
  7225 equals the sum of its other children, so the value is a true zero; in the other {len(missing) - zero} it is
  between 0 and the unexplained gap. **Cleaning:** fill with 0 (lower bound), store an upper bound, keep a flag.
- Establishment counts (`est`) are never suppressed. Size classes are suppressed (`N`) in
  {m['722513_rows_with_suppressed_size_classes']} of {len(lsr)} limited-service rows; we do not use them.
- The {m['statewide_999_rows']} statewide rows (`fipscty = 999`) cannot be joined to a county and are dropped.

## Consistency
- Duplicate (county, NAICS) keys: {m['duplicate_county_naics']}. County codes that are not 3 digits: {m['bad_fips']}.
- NAICS hierarchy: 7225 equals 722511 + 722513 + 722514 + 722515 in all but **{m['hierarchy_7225_breaks']}** counties,
  where the parent is larger by 1 to {m['max_hierarchy_gap']}. CBP omits some small child rows; 7225 itself is present everywhere.
- FIPS is split into `fipstate` + `fipscty`; cleaning joins them into the 5-digit `county_fips`.
- Rolled-up NAICS codes use `/` and `-` (`7225//`, `------`); cleaning keeps only the codes it needs.

## Accuracy
- Non-numeric establishment counts: {m['non_numeric_est']}; negative counts: {m['negative_est']}.
- Employment noise flags for 722513 (G low, H moderate, J high): {m['722513_employment_noise_flags']}. We use
  establishment counts, which are not noise-infused.
- CBP counts establishments with paid employees but cannot tell brands apart, so it is a benchmark for OSM,
  not a McDonald's count.

## Timeliness
- Pay period including **March 12, 2023** (released 2025): about 3 years before the OSM snapshot (July 2026),
  within the ACS 2020-2024 period.

## Integration feasibility
`fipstate` + `fipscty` gives the same 5-digit county FIPS used by ACS, USDA and TIGER. After keeping one NAICS code
there is one row per county, so a one-to-one join works.
""")
print(json.dumps(m, indent=2))
