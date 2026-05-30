"""
Colorado Information Marketplace (data.colorado.gov) Socrata connector.

Library usage:
  from datasources.coloradogov import search_catalog, fetch_dataset
  from datasources._http import make_session

  session = make_session()
  catalog = search_catalog("traffic crashes", session, limit=10)
  df      = fetch_dataset("ab12-3xyz", session)

CLI usage (after uv sync):
  collect-colorado                                      # catalog search only
  COLORADO_DATASET_ID=<id> collect-colorado             # search + download
  COLORADO_SEARCH="traffic" collect-colorado            # custom search query

Environment variables:
  COLORADO_SEARCH      Search query (default: "colorado county")
  COLORADO_DATASET_ID  4×4 Socrata dataset ID to download

No API key required.
"""

import os
import time
import requests
import pandas as pd
from pathlib import Path

from ._http import make_session

DISCOVERY_URL = "https://api.us.socrata.com/api/catalog/v1"
SODA_URL      = "https://data.colorado.gov/resource/{dataset_id}.json"
DOMAIN        = "data.colorado.gov"
PAGE_SIZE     = 50_000


def search_catalog(
    query: str,
    session: requests.Session,
    limit: int = 30,
    domain: str = DOMAIN,
) -> pd.DataFrame:
    params = {
        "domains":        domain,
        "search_context": domain,
        "q":              query,
        "limit":          limit,
        "order":          "relevance",
    }
    resp = session.get(DISCOVERY_URL, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    records = []
    for entry in data.get("results", []):
        resource  = entry.get("resource", {})
        classific = entry.get("classification", {})
        records.append({
            "dataset_id":  resource.get("id", ""),
            "name":        resource.get("name", ""),
            "description": (resource.get("description") or "")[:200],
            "type":        resource.get("type", ""),
            "updated":     resource.get("updatedAt", ""),
            "rows":        resource.get("row_count"),
            "category":    classific.get("domain_category", ""),
            "tags":        ", ".join(classific.get("domain_tags", [])[:5]),
            "soda_url":    SODA_URL.format(dataset_id=resource.get("id", "")),
        })

    return pd.DataFrame(records)


def fetch_dataset(
    dataset_id: str,
    session: requests.Session,
    domain: str = DOMAIN,
) -> pd.DataFrame:
    url    = f"https://{domain}/resource/{dataset_id}.json"
    frames = []
    offset = 0
    page   = 1
    while True:
        params = {"$limit": PAGE_SIZE, "$offset": offset}
        print(f"  page {page} (offset {offset:,})...", end=" ", flush=True)
        resp = session.get(url, params=params, timeout=60)
        resp.raise_for_status()
        rows = resp.json()
        print(f"{len(rows):,} rows")

        if not rows:
            break

        frames.append(pd.DataFrame(rows))
        if len(rows) < PAGE_SIZE:
            break

        offset += PAGE_SIZE
        page   += 1
        time.sleep(0.3)

    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def main():
    search_query = os.environ.get("COLORADO_SEARCH", "colorado county")
    dataset_id   = os.environ.get("COLORADO_DATASET_ID", "")

    Path("data").mkdir(exist_ok=True)
    session = make_session()

    print(f"Searching Colorado Information Marketplace for '{search_query}'...")
    catalog = search_catalog(search_query, session)
    out_catalog = Path("data/co_catalog.parquet")
    catalog.to_parquet(out_catalog, index=False)
    print(f"Saved {len(catalog)} results → {out_catalog}\n")
    print(f"{'ID':<12} {'Rows':>8}  {'Category':<25} Name")
    print("-" * 80)
    for _, row in catalog.iterrows():
        rows_str = f"{int(row['rows']):,}" if pd.notna(row["rows"]) else "?"
        print(f"{row['dataset_id']:<12} {rows_str:>8}  {str(row['category']):<25} {row['name']}")

    if not dataset_id:
        print("\nTo download a dataset, set COLORADO_DATASET_ID=<id> and re-run.")
        print("Use the IDs printed above or browse https://data.colorado.gov")
        return

    print(f"\nDownloading dataset {dataset_id}...")
    df = fetch_dataset(dataset_id, session)

    if df.empty:
        print("No data returned — check the dataset ID.")
        return

    out = Path("data/co_dataset.parquet")
    df.to_parquet(out, index=False)
    print(f"\nSaved {len(df):,} rows × {len(df.columns)} cols → {out}")
    print(df.dtypes)
    print(df.head())


if __name__ == "__main__":
    main()
