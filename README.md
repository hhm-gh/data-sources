> ⚠️ **Work in progress** — connectors are functional but documentation and examples are still being assembled.

# data-sources

Reusable Python connectors for the top US public data APIs. Structured as an installable package so connectors can be imported into any project.

## APIs covered

| Module | Source | Key required |
|--------|--------|-------------|
| `datasources.census` | US Census Bureau ACS | Yes (free) |
| `datasources.bls` | Bureau of Labor Statistics | Optional (free) |
| `datasources.fred` | Federal Reserve (FRED) | Yes (free) |
| `datasources.datagov` | Data.gov catalog + EPA AQI | No |
| `datasources.cdc` | CDC / data.cdc.gov (SODA) | No |
| `datasources.coloradogov` | Colorado Information Marketplace | No |

See [`apis.md`](apis.md) for a full summary of national sources and [`apis-CO.md`](apis-CO.md) for Colorado-specific sources.

## Setup

**Install dependencies:**
```bash
uv sync
```

**Add API keys** — copy `.env.example` to `.env` and fill in:
```bash
cp .env.example .env
```

```
CENSUS_API_KEY=   # https://api.census.gov/data/key_signup.html
FRED_API_KEY=     # https://fred.stlouisfed.org/docs/api/api_key.html
BLS_API_KEY=      # optional — https://data.bls.gov/registrationEngine/
```

## Run the collectors

After `uv sync`, each collector is available as a CLI command:

```bash
collect-census      # → data/census_demo.parquet
collect-bls         # → data/bls_national.parquet
collect-fred        # → data/fred_indicators.parquet
collect-datagov     # → data/datagov_catalog.parquet + data/epa_aqi.parquet
collect-cdc         # → data/cdc_mortality.parquet
collect-colorado    # → data/co_catalog.parquet (+ data/co_dataset.parquet if ID set)
```

Then assemble into a combined panel:
```bash
uv run assemble.py  # → data/panel.parquet + data/panel.duckdb
```

### Colorado dataset discovery

The Colorado connector is a two-step workflow:

```bash
# Step 1 — find a dataset ID
collect-colorado

# Step 2 — download it
COLORADO_DATASET_ID=ab12-3xyz collect-colorado
```

## Use as a library in another project

```bash
uv add /path/to/data-sources --editable
```

Then import directly:

```python
import os
from datasources.census import fetch_year, clean, YEARS
from datasources.fred import fetch_annual
from datasources._http import make_session
from fredapi import Fred

session = make_session()
df = fetch_year(2023, os.environ["CENSUS_API_KEY"], session)
df = clean(df)

fred = Fred(api_key=os.environ["FRED_API_KEY"])
macro = fetch_annual(fred, series={"GDPC1": "real_gdp_bil"})
```

## Stack

- Python 3.14, [uv](https://docs.astral.sh/uv/)
- `pandas`, `pyarrow` — data manipulation and parquet I/O
- `requests` — HTTP with automatic retry
- `fredapi` — FRED SDK
- `duckdb` — SQL-queryable output
- `marimo`, `altair` — interactive notebooks and charts
