"""
US Census Bureau ACS 1-year demographic connector.

Library usage:
  from datasources.census import fetch_year, clean, YEARS, BASE_URL
  import os
  from datasources._http import make_session

  session = make_session()
  df = fetch_year(2023, os.environ["CENSUS_API_KEY"], session)
  df = clean(df)

CLI usage (after uv sync):
  CENSUS_API_KEY=<key> collect-census

Variables collected:
  B01003_001E  total population
  B01002_001E  median age
  B19013_001E  median household income
  B17001_001E  poverty universe (total)
  B17001_002E  below poverty level
  B15003_001E  education universe (pop 25+)
  B15003_022E  bachelor's degree
  B15003_023E  master's degree
  B15003_024E  professional school degree
  B15003_025E  doctorate degree
  B05001_001E  nativity universe (total)
  B05001_006E  not a US citizen

Free key: https://api.census.gov/data/key_signup.html
"""

import os
import sys
import time
import requests
import pandas as pd
from pathlib import Path

from ._http import make_session

BASE_URL = "https://api.census.gov/data/{year}/acs/acs1"

VARIABLES = [
    "NAME",
    "B01003_001E",  # total population
    "B01002_001E",  # median age
    "B19013_001E",  # median household income
    "B17001_001E",  # poverty universe
    "B17001_002E",  # below poverty level
    "B15003_001E",  # education universe (25+)
    "B15003_022E",  # bachelor's degree
    "B15003_023E",  # master's degree
    "B15003_024E",  # professional school degree
    "B15003_025E",  # doctorate degree
    "B05001_001E",  # nativity universe
    "B05001_006E",  # not a US citizen
]

# ACS 1-year 2020 was not released due to COVID data quality issues
YEARS = [y for y in range(2010, 2025) if y != 2020]


def fetch_year(year: int, api_key: str, session: requests.Session) -> pd.DataFrame:
    params = {
        "get": ",".join(VARIABLES),
        "for": "state:*",
        "key": api_key,
    }
    resp = session.get(BASE_URL.format(year=year), params=params, timeout=60)
    resp.raise_for_status()
    header, *rows = resp.json()
    df = pd.DataFrame(rows, columns=header)
    df["year"] = year
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={
        "NAME":        "state_name",
        "state":       "fips_state",
        "B01003_001E": "population",
        "B01002_001E": "median_age",
        "B19013_001E": "median_household_income",
        "B17001_001E": "poverty_universe",
        "B17001_002E": "below_poverty",
        "B15003_001E": "edu_universe",
        "B15003_022E": "edu_bachelors",
        "B15003_023E": "edu_masters",
        "B15003_024E": "edu_professional",
        "B15003_025E": "edu_doctorate",
        "B05001_001E": "nativity_universe",
        "B05001_006E": "noncitizens",
    })

    numeric_cols = [
        "population", "median_age", "median_household_income",
        "poverty_universe", "below_poverty",
        "edu_universe", "edu_bachelors", "edu_masters", "edu_professional", "edu_doctorate",
        "nativity_universe", "noncitizens",
    ]
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Census negative values are sentinel codes meaning "not available"
    for col in numeric_cols:
        df.loc[df[col] < 0, col] = None

    df["poverty_rate"] = df["below_poverty"] / df["poverty_universe"]
    df["bachelors_or_higher"] = (
        df[["edu_bachelors", "edu_masters", "edu_professional", "edu_doctorate"]].sum(axis=1)
        / df["edu_universe"]
    )
    df["noncitizen_share"] = df["noncitizens"] / df["nativity_universe"]

    return df[[
        "fips_state", "state_name", "year",
        "population", "median_age", "median_household_income",
        "poverty_rate", "bachelors_or_higher", "noncitizen_share",
    ]]


def main():
    api_key = os.environ.get("CENSUS_API_KEY", "")
    if not api_key:
        print("Error: set CENSUS_API_KEY environment variable")
        print("Free key: https://api.census.gov/data/key_signup.html")
        sys.exit(1)

    Path("data").mkdir(exist_ok=True)
    session = make_session()

    frames = []
    print("Fetching Census ACS 1-year demographics...")
    for year in YEARS:
        print(f"  {year}...", end=" ", flush=True)
        try:
            df = fetch_year(year, api_key, session)
            frames.append(df)
            print("ok")
        except (requests.HTTPError, requests.ReadTimeout) as e:
            status = getattr(getattr(e, "response", None), "status_code", "timeout")
            print(f"{status} — skipping")
        time.sleep(0.3)

    combined = pd.concat(frames, ignore_index=True)
    combined = clean(combined)

    out = Path("data/census_demo.parquet")
    combined.to_parquet(out, index=False)
    print(f"\nSaved {len(combined)} rows → {out}")
    print(combined.dtypes)
    print(combined.head())


if __name__ == "__main__":
    main()
