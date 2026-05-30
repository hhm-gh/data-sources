"""
CDC Socrata (SODA) connector — leading causes of death by state.

Library usage:
  from datasources.cdc import fetch_all, clean, SODA_URL
  from datasources._http import make_session

  session = make_session()
  raw = fetch_all(session)
  df  = clean(raw)

CLI usage (after uv sync):
  collect-cdc

Source: NCHS - Leading Causes of Death: United States
Dataset: bi63-dtpu  (data.cdc.gov, no key required)
Coverage: 1999-2017, state level

For other CDC datasets, swap SODA_URL for any endpoint at data.cdc.gov/resource/<id>.json.
For more recent mortality data see: https://data.cdc.gov/browse?tags=mortality
"""

import time
import requests
import pandas as pd
from pathlib import Path

from ._http import make_session

SODA_URL  = "https://data.cdc.gov/resource/bi63-dtpu.json"
PAGE_SIZE = 50_000


def fetch_all(session: requests.Session, url: str = SODA_URL) -> pd.DataFrame:
    """Paginate through a full SODA dataset."""
    frames = []
    offset = 0
    page   = 1
    while True:
        params = {"$limit": PAGE_SIZE, "$offset": offset, "$order": "year,state,cause_name"}
        print(f"  page {page} (offset {offset})...", end=" ", flush=True)
        resp = session.get(url, params=params, timeout=60)
        resp.raise_for_status()
        rows = resp.json()
        print(f"{len(rows)} rows")

        if not rows:
            break

        frames.append(pd.DataFrame(rows))
        if len(rows) < PAGE_SIZE:
            break

        offset += PAGE_SIZE
        page   += 1
        time.sleep(0.3)

    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def clean(df: pd.DataFrame) -> pd.DataFrame:
    keep = ["year", "state", "cause_name", "deaths", "age_adjusted_death_rate"]
    df = df[[c for c in keep if c in df.columns]].copy()

    df["year"]                    = pd.to_numeric(df["year"], errors="coerce")
    df["deaths"]                  = pd.to_numeric(df["deaths"], errors="coerce")
    df["age_adjusted_death_rate"] = pd.to_numeric(df["age_adjusted_death_rate"], errors="coerce")

    # Drop the national aggregate row — keep state-level only
    df = df[df["state"] != "United States"].copy()

    return df.sort_values(["year", "state", "cause_name"]).reset_index(drop=True)


def main():
    Path("data").mkdir(exist_ok=True)
    session = make_session()

    print("Fetching CDC leading causes of death (1999-2017)...")
    raw = fetch_all(session)
    print(f"  Total raw rows: {len(raw):,}")

    df = clean(raw)

    out = Path("data/cdc_mortality.parquet")
    df.to_parquet(out, index=False)
    print(f"\nSaved {len(df):,} rows → {out}")
    print(df.dtypes)
    print(f"\nYears covered: {sorted(df['year'].dropna().astype(int).unique())}")
    print(f"States: {df['state'].nunique()}")
    print(f"Causes: {sorted(df['cause_name'].unique())}")
    print(df.head())


if __name__ == "__main__":
    main()
