"""Clean County Business Patterns 2023 into one row per Illinois county.

Owner: Mahitha Pamulapati
Input : data/raw/cbp/cbp_2023_illinois.csv
Output: data/processed/cbp_county_clean.csv

Steps (each fixes an issue in reports/quality/pre_cbp.md)
  1. Drop statewide "999" rows (no county).
  2. Keep NAICS 722513 (limited-service), 722511 (full-service), 7225 (all restaurants)
     and the other 7225 children needed for the bound in step 5.
  3. Build the 5-digit county FIPS.
  4. One row per county.
  5. Missing 722513 rows: fill with 0 (lower bound), store an upper bound = 7225 minus
     its other children, and flag the row.

Usage:  python -m scripts.clean.clean_cbp
"""
import pandas as pd

from scripts.common import PROCESSED, RAW

df = pd.read_csv(RAW / "cbp" / "cbp_2023_illinois.csv", dtype=str)
df = df[df["fipscty"] != "999"]
df["county_fips"] = df["fipstate"] + df["fipscty"]
df["est"] = df["est"].astype(int)
w = df.pivot_table(index="county_fips", columns="naics", values="est", aggfunc="sum")

out = pd.DataFrame(index=w.index)
out["cbp_limited_service_est"] = w["722513"].fillna(0).astype(int)
gap = w["7225//"] - w[["722511", "722513", "722514", "722515"]].fillna(0).sum(axis=1)
out["cbp_limited_service_upper"] = (out["cbp_limited_service_est"] + gap.where(w["722513"].isna(), 0)).astype(int)
out["cbp_limited_service_missing"] = w["722513"].isna()
out["cbp_full_service_est"] = w["722511"].fillna(0).astype(int)
out["cbp_restaurants_est"] = w["7225//"].astype(int)
out.reset_index().to_csv(PROCESSED / "cbp_county_clean.csv", index=False)
print(len(out), "counties; filled limited-service rows:", int(out["cbp_limited_service_missing"].sum()))
