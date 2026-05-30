"""
Federal Reserve Economic Data (FRED) macro indicators connector.

Library usage:
  from datasources.fred import fetch_annual, SERIES
  from fredapi import Fred

  fred = Fred(api_key="your_key")
  df = fetch_annual(fred)           # all series, annual averages
  gdp = fetch_annual(fred, series={"GDPC1": "real_gdp_bil"})  # single series

CLI usage (after uv sync):
  FRED_API_KEY=<key> collect-fred

Series (all aggregated to annual averages):
  GDPC1     Real GDP (billions of chained 2017 dollars, quarterly)
  CPIAUCSL  CPI-U all items, seasonally adjusted (index, 1982-84=100, monthly)
  PCEPI     PCE price index (index, 2017=100, monthly)
  FEDFUNDS  Federal funds effective rate (%, monthly)
  GS10      10-year Treasury constant maturity rate (%, monthly)
  UNRATE    National civilian unemployment rate (%, monthly)

Free key: https://fred.stlouisfed.org/docs/api/api_key.html
"""

import os
import sys
import pandas as pd
from fredapi import Fred
from pathlib import Path

SERIES = {
    "GDPC1":    "real_gdp_bil",
    "CPIAUCSL": "cpi_index",
    "PCEPI":    "pce_price_index",
    "FEDFUNDS": "fed_funds_rate",
    "GS10":     "treasury_10yr",
    "UNRATE":   "unemployment_rate",
}

START = "2010-01-01"
END   = "2024-12-31"


def fetch_annual(
    fred: Fred,
    series: dict[str, str] | None = None,
    start: str = START,
    end: str = END,
) -> pd.DataFrame:
    """Fetch one or more FRED series and return annual averages in wide format."""
    if series is None:
        series = SERIES

    annual_parts = []
    for sid, col in series.items():
        print(f"  {sid}...", end=" ", flush=True)
        raw = fred.get_series(sid, observation_start=start, observation_end=end)
        annual = (
            raw.dropna()
            .resample("YE")
            .mean()
            .reset_index()
        )
        annual.columns = ["date", col]
        annual["year"] = annual["date"].dt.year
        annual_parts.append(annual[["year", col]])
        print("ok")

    result = annual_parts[0]
    for part in annual_parts[1:]:
        result = result.merge(part, on="year", how="outer")

    return result.sort_values("year").reset_index(drop=True)


def main():
    api_key = os.environ.get("FRED_API_KEY", "")
    if not api_key:
        print("Error: set FRED_API_KEY environment variable")
        print("Free key: https://fred.stlouisfed.org/docs/api/api_key.html")
        sys.exit(1)

    Path("data").mkdir(exist_ok=True)
    fred = Fred(api_key=api_key)

    print("Fetching FRED macro indicators...")
    df = fetch_annual(fred)

    out = Path("data/fred_indicators.parquet")
    df.to_parquet(out, index=False)
    print(f"\nSaved {len(df)} rows → {out}")
    print(df.to_string(index=False))


if __name__ == "__main__":
    main()
