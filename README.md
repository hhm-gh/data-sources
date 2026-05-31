> ⚠️ **Work in progress** — connectors are functional but documentation and examples are still being assembled.

# data-sources

Reusable Python connectors for the top US public data APIs, packaged so they can be imported into any project with a single `uv add`.

**Repo:** https://github.com/hhm-gh/data-sources

## APIs covered

| Module | Source | Key required |
|--------|--------|-------------|
| `datasources.census` | US Census Bureau ACS 1-year | Yes (free) |
| `datasources.bls` | Bureau of Labor Statistics | Optional (free) |
| `datasources.fred` | Federal Reserve (FRED) | Yes (free) |
| `datasources.datagov` | Data.gov CKAN catalog + EPA AQI | No |
| `datasources.cdc` | CDC / data.cdc.gov (Socrata SODA) | No |
| `datasources.coloradogov` | Colorado Information Marketplace | No |

See [`apis.md`](apis.md) for full national source details and [`apis-CO.md`](apis-CO.md) for Colorado-specific sources.

## Project structure

```
data-sources/
├── src/datasources/        installable package
│   ├── _http.py            shared make_session() with retry logic
│   ├── census.py           Census ACS connector
│   ├── bls.py              BLS national series connector
│   ├── fred.py             FRED macro indicators connector
│   ├── datagov.py          Data.gov CKAN catalog + EPA AQI connector
│   ├── cdc.py              CDC SODA connector
│   └── coloradogov.py      Colorado Information Marketplace connector
├── assemble.py             project-level panel assembly (Census + BLS + FRED)
├── apis.md                 national API reference
├── apis-CO.md              Colorado source reference
└── .env.example            API key template
```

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

Then assemble into a combined state × year panel:
```bash
uv run assemble.py  # → data/panel.parquet + data/panel.duckdb
```

The assembled panel joins Census demographics + BLS national series + FRED macro indicators on `(fips_state, year)`. CDC mortality and EPA AQI have different granularity (cause/county) and are queried directly from their parquet files.

### Colorado dataset discovery

The Colorado connector is a two-step workflow:

```bash
# Step 1 — search the catalog, prints dataset IDs
collect-colorado

# Step 2 — download a specific dataset
COLORADO_DATASET_ID=ab12-3xyz collect-colorado

# Custom search query
COLORADO_SEARCH="traffic crashes" collect-colorado
```

## Use as a library in another project

```bash
uv add /Users/hhm/code/data-sources --editable
```

Then import directly:

```python
import os
from datasources._http import make_session
from datasources.census import fetch_year, clean, YEARS
from datasources.bls import fetch_batch, parse_to_annual, SERIES as BLS_SERIES
from datasources.fred import fetch_annual
from datasources.cdc import fetch_all as fetch_cdc, clean as clean_cdc
from datasources.coloradogov import search_catalog, fetch_dataset
from fredapi import Fred

# Census — state demographics by year
session = make_session()
raw = fetch_year(2023, os.environ["CENSUS_API_KEY"], session)
df  = clean(raw)

# FRED — macro indicators, annual averages
fred  = Fred(api_key=os.environ["FRED_API_KEY"])
macro = fetch_annual(fred)                              # all default series
gdp   = fetch_annual(fred, series={"GDPC1": "real_gdp_bil"})  # single series

# Colorado — catalog search + dataset download
catalog = search_catalog("traffic crashes", session, limit=10)
data    = fetch_dataset("ab12-3xyz", session)
```

## Public API reference

### `datasources._http`
| Symbol | Description |
|--------|-------------|
| `make_session() → Session` | requests.Session with 3-retry exponential backoff on 5xx |

### `datasources.census`
| Symbol | Description |
|--------|-------------|
| `fetch_year(year, api_key, session) → DataFrame` | Raw ACS 1-year data, all states |
| `clean(df) → DataFrame` | Rename, coerce types, drop sentinels, compute derived rates |
| `VARIABLES` | List of ACS variable codes fetched |
| `YEARS` | `range(2010, 2025)` excluding 2020 |
| `BASE_URL` | `https://api.census.gov/data/{year}/acs/acs1` |

### `datasources.bls`
| Symbol | Description |
|--------|-------------|
| `fetch_batch(series_ids, start_year, end_year, api_key, session) → list[dict]` | Raw BLS API v2 response |
| `parse_to_annual(series_list) → DataFrame` | Wide annual averages, one column per series |
| `SERIES` | `dict` mapping series ID → column name |
| `YEARS` | `range(2010, 2025)` |

### `datasources.fred`
| Symbol | Description |
|--------|-------------|
| `fetch_annual(fred, series=None, start=START, end=END) → DataFrame` | Annual averages, wide format |
| `SERIES` | Default series dict (GDPC1, CPIAUCSL, PCEPI, FEDFUNDS, GS10, UNRATE) |

### `datasources.datagov`
| Symbol | Description |
|--------|-------------|
| `search_catalog(query, rows, session) → DataFrame` | CKAN package search results with CSV URLs |
| `fetch_aqi_year(year, session) → DataFrame` | EPA annual AQI by county (downloads ZIP) |
| `YEARS` | `range(2010, 2025)` |

### `datasources.cdc`
| Symbol | Description |
|--------|-------------|
| `fetch_all(session, url=SODA_URL) → DataFrame` | Paginated SODA fetch (works for any CDC dataset) |
| `clean(df) → DataFrame` | Coerce types, drop national aggregate row |
| `SODA_URL` | Default dataset endpoint (leading causes of death, 1999-2017) |

### `datasources.coloradogov`
| Symbol | Description |
|--------|-------------|
| `search_catalog(query, session, limit=30, domain=DOMAIN) → DataFrame` | Socrata Discovery API search |
| `fetch_dataset(dataset_id, session, domain=DOMAIN) → DataFrame` | Paginated SODA download |
| `DOMAIN` | `"data.colorado.gov"` |

## Adding a new connector

1. Create `src/datasources/newconnector.py` following this pattern:
```python
from ._http import make_session

def fetch_*(...) -> pd.DataFrame:
    ...

def clean(df: pd.DataFrame) -> pd.DataFrame:
    ...

def main():
    Path("data").mkdir(exist_ok=True)
    session = make_session()
    ...
    df.to_parquet("data/output.parquet", index=False)

if __name__ == "__main__":
    main()
```

2. Add to `src/datasources/__init__.py`:
```python
from . import newconnector
```

3. Add a CLI entry point to `pyproject.toml`:
```toml
[project.scripts]
collect-new = "datasources.newconnector:main"
```

4. Run `uv sync` to register the new command.

## Stack

- Python 3.14, [uv](https://docs.astral.sh/uv/)
- `pandas`, `pyarrow` — data manipulation and parquet I/O
- `requests` — HTTP with automatic retry
- `fredapi` — FRED SDK
- `duckdb` — SQL-queryable output
- `marimo`, `altair` — interactive notebooks and charts
