"""
Bureau of Labor Statistics (BLS) national time series connector.

Library usage:
  from datasources.bls import fetch_batch, parse_to_annual, SERIES
  from datasources._http import make_session
  import json

  session = make_session()
  series_list = fetch_batch(list(SERIES), 2015, 2024, api_key="", session=session)
  df = parse_to_annual(series_list)

CLI usage (after uv sync):
  collect-bls
  BLS_API_KEY=<key> collect-bls

Series:
  LNS14000000    National unemployment rate (%, seasonally adjusted)
  CUUR0000SA0    CPI-U all items, not seasonally adjusted (index, 1982-84=100)
  CES0000000001  Total nonfarm payrolls, SA (thousands of jobs)

BLS API v2 limits: 25 series / 10 years without key; 50 series / 20 years with key.
Note: BLS returns HTTP 200 even on errors — always check result["status"].

Free key: https://data.bls.gov/registrationEngine/
"""

import os
import json
import time
import requests
import pandas as pd
from pathlib import Path

from ._http import make_session

BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"

SERIES = {
    "LNS14000000":   "unemployment_rate",
    "CUUR0000SA0":   "cpi_all_items",
    "CES0000000001": "nonfarm_payrolls_000s",
}

START_YEAR = 2010
END_YEAR   = 2024
YEARS      = list(range(START_YEAR, END_YEAR + 1))


def fetch_batch(
    series_ids: list[str],
    start_year: int,
    end_year: int,
    api_key: str,
    session: requests.Session,
) -> list[dict]:
    payload: dict = {
        "seriesid":  series_ids,
        "startyear": str(start_year),
        "endyear":   str(end_year),
    }
    if api_key:
        payload["registrationkey"] = api_key

    resp = session.post(
        BLS_URL,
        data=json.dumps(payload),
        headers={"Content-Type": "application/json"},
        timeout=60,
    )
    resp.raise_for_status()
    result = resp.json()

    if result.get("status") != "REQUEST_SUCCEEDED":
        msg = result.get("message", result.get("status"))
        raise RuntimeError(f"BLS API error: {msg}")

    return result["Results"]["series"]


def parse_to_annual(series_list: list[dict]) -> pd.DataFrame:
    rows = []
    for s in series_list:
        sid = s["seriesID"]
        col = SERIES.get(sid, sid)
        for obs in s["data"]:
            period = obs["period"]
            if not period.startswith("M"):
                continue
            try:
                rows.append({
                    "series_id": sid,
                    "col":       col,
                    "year":      int(obs["year"]),
                    "period":    period,
                    "value":     float(obs["value"]),
                })
            except (ValueError, KeyError):
                pass

    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["year"] + list(SERIES.values()))

    annual_parts = []
    for sid, col in SERIES.items():
        sub = df[df["series_id"] == sid]
        # M13 is the pre-computed annual average; fall back to averaging monthly periods
        m13 = sub[sub["period"] == "M13"]
        if not m13.empty:
            part = m13[["year", "value"]].copy()
        else:
            part = sub[sub["period"] != "M13"].groupby("year")["value"].mean().reset_index()
        annual_parts.append(part.rename(columns={"value": col}))

    result = annual_parts[0]
    for part in annual_parts[1:]:
        result = result.merge(part, on="year", how="outer")

    return result.sort_values("year").reset_index(drop=True)


def main():
    api_key  = os.environ.get("BLS_API_KEY", "")
    max_years = 20 if api_key else 10

    Path("data").mkdir(exist_ok=True)
    session = make_session()

    all_series  = list(SERIES.keys())
    time_batches = [YEARS[i:i + max_years] for i in range(0, len(YEARS), max_years)]
    time_ranges  = [(b[0], b[-1]) for b in time_batches]

    frames = []
    print("Fetching BLS national series...")
    for i, (start, end) in enumerate(time_ranges, 1):
        print(f"  [{i}/{len(time_ranges)}] {start}-{end}...", end=" ", flush=True)
        series_list = fetch_batch(all_series, start, end, api_key, session)
        df = parse_to_annual(series_list)
        frames.append(df)
        print(f"ok ({len(df)} rows)")
        time.sleep(0.5)

    combined = pd.concat(frames, ignore_index=True)
    combined = combined.drop_duplicates("year")
    combined = combined.sort_values("year").reset_index(drop=True)

    out = Path("data/bls_national.parquet")
    combined.to_parquet(out, index=False)
    print(f"\nSaved {len(combined)} rows → {out}")
    print(combined.to_string(index=False))


if __name__ == "__main__":
    main()
