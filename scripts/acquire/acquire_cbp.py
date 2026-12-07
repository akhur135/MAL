"""Download County Business Patterns 2023 and save the Illinois rows.

Owner: Mahitha Pamulapati
Outputs: data/raw/cbp/cbp_2023_illinois.csv (committed)
         data/cache/cbp23co.zip (13 MB national file, git-ignored; only downloaded when the extract is missing)
Usage:  python -m scripts.acquire.acquire_cbp [--refresh]
"""
import sys

import pandas as pd
import requests

from scripts.common import DATA, RAW, USER_AGENT, already_have, record_in_manifest

URL = "https://www2.census.gov/programs-surveys/cbp/datasets/2023/cbp23co.zip"
ZIP = DATA / "cache" / "cbp23co.zip"
OUT = RAW / "cbp" / "cbp_2023_illinois.csv"
refresh = "--refresh" in sys.argv
ZIP.parent.mkdir(parents=True, exist_ok=True)
OUT.parent.mkdir(parents=True, exist_ok=True)

if (refresh or not OUT.exists()) and not already_have(ZIP, refresh):
    ZIP.write_bytes(requests.get(URL, headers={"User-Agent": USER_AGENT}, timeout=600).content)
    record_in_manifest(ZIP, "U.S. Census Bureau, County Business Patterns 2023, county file (public domain)", URL,
                       "National file, not committed; NAICS 2022; pay period including March 12, 2023")

if refresh or not OUT.exists():
    df = pd.read_csv(ZIP, dtype=str, keep_default_na=False)
    df[df["fipstate"] == "17"].to_csv(OUT, index=False)
    record_in_manifest(OUT, "Derived: Illinois rows of cbp23co.zip, unmodified", URL)
    print("Saved", OUT)
else:
    already_have(OUT, False)
