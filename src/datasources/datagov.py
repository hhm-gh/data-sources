"""
Data.gov CKAN catalog and EPA AQI connector.

Library usage:
  from datasources.datagov import search_catalog, fetch_aqi_year, YEARS
  from datasources._http import make_session

  session = make_session()
  catalog = search_catalog("water quality state", rows=10, session=session)
  aqi_df  = fetch_aqi_year(2023, session)

CLI usage (after uv sync):
  collect-datagov

Part 1 — CKAN catalog search (catalog.data.gov/api/3):
  No API key required. Use to discover dataset CSV URLs.

Part 2 — EPA AQI county download:
  Annual summary files from EPA Air Quality System (aqs.epa.gov).
  No API key required.
  Columns: state, county, year, days_with_aqi, good_days, moderate_days,
           unhealthy_sensitive_days, unhealthy_days, very_unhealthy_days,
           hazardous_days, max_aqi, pct90_aqi, median_aqi
"""

import io
import time
import zipfile
import requests
import pandas as pd
from pathlib import Path

from ._http import make_session

CKAN_SEARCH_URL = "https://catalog.data.gov/api/3/action/package_search"
AQI_URL         = "https://aqs.epa.gov/aqsweb/airdata/annual_aqi_by_county_{year}.zip"

YEARS = list(range(2010, 2025))

AQI_RENAME = {
    "State":                               "state",
    "County":                              "county",
    "Year":                                "year",
    "Days with AQI":                       "days_with_aqi",
    "Good Days":                           "good_days",
    "Moderate Days":                       "moderate_days",
    "Unhealthy for Sensitive Groups Days": "unhealthy_sensitive_days",
    "Unhealthy Days":                      "unhealthy_days",
    "Very Unhealthy Days":                 "very_unhealthy_days",
    "Hazardous Days":                      "hazardous_days",
    "Max AQI":                             "max_aqi",
    "90th Percentile AQI":                 "pct90_aqi",
    "Median AQI":                          "median_aqi",
}


def search_catalog(query: str, rows: int, session: requests.Session) -> pd.DataFrame:
    params = {"q": query, "rows": rows, "sort": "score desc, metadata_modified desc"}
    resp = session.get(CKAN_SEARCH_URL, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    if not data.get("success"):
        raise RuntimeError(f"CKAN error: {data}")

    records = []
    for pkg in data["result"]["results"]:
        resources = pkg.get("resources", [])
        csv_urls = [r["url"] for r in resources if r.get("format", "").upper() == "CSV"]
        records.append({
            "title":        pkg.get("title", ""),
            "organization": (pkg.get("organization") or {}).get("title", ""),
            "modified":     pkg.get("metadata_modified", ""),
            "notes":        (pkg.get("notes") or "")[:200],
            "csv_urls":     " | ".join(csv_urls[:3]),
            "dataset_url":  f"https://catalog.data.gov/dataset/{pkg.get('name', '')}",
        })

    return pd.DataFrame(records)


def fetch_aqi_year(year: int, session: requests.Session) -> pd.DataFrame:
    url = AQI_URL.format(year=year)
    resp = session.get(url, timeout=120)
    resp.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        csv_name = zf.namelist()[0]
        with zf.open(csv_name) as f:
            df = pd.read_csv(f)

    df = df.rename(columns=AQI_RENAME)
    return df[[c for c in AQI_RENAME.values() if c in df.columns]]


def main():
    Path("data").mkdir(exist_ok=True)
    session = make_session()

    print("Searching Data.gov catalog for 'air quality state annual'...")
    catalog_df = search_catalog("air quality state annual", rows=20, session=session)
    out_catalog = Path("data/datagov_catalog.parquet")
    catalog_df.to_parquet(out_catalog, index=False)
    print(f"  Saved {len(catalog_df)} results → {out_catalog}")
    for _, row in catalog_df.head(5).iterrows():
        print(f"    [{row['organization']}] {row['title']}")

    print("\nDownloading EPA annual AQI by county...")
    frames = []
    for year in YEARS:
        print(f"  {year}...", end=" ", flush=True)
        try:
            df = fetch_aqi_year(year, session)
            frames.append(df)
            print(f"ok ({len(df):,} counties)")
        except (requests.HTTPError, requests.ReadTimeout) as e:
            status = getattr(getattr(e, "response", None), "status_code", "timeout")
            print(f"{status} — skipping")
        time.sleep(0.3)

    combined = pd.concat(frames, ignore_index=True)
    out_aqi = Path("data/epa_aqi.parquet")
    combined.to_parquet(out_aqi, index=False)
    print(f"\nSaved {len(combined):,} rows → {out_aqi}")
    print(combined.dtypes)
    print(combined.head())


if __name__ == "__main__":
    main()
