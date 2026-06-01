# data-sources

Reusable data connectors for US public data APIs. Each connector is a standalone module
in `src/datasources/` that can be imported by any project or run as a CLI entry point.

## Connectors

| Module | API | Key required |
|--------|-----|--------------|
| `coloradogov.py` | Socrata (data.colorado.gov) | No |
| `census.py` | Census Bureau ACS | Yes — `CENSUS_API_KEY` |
| `bls.py` | Bureau of Labor Statistics | Optional (`BLS_API_KEY`) |
| `cdc.py` | CDC / data.cdc.gov (Socrata) | No |
| `datagov.py` | data.gov | No |
| `fred.py` | Federal Reserve (FRED) | Yes — `FRED_API_KEY` |

## Usage pattern

Each connector exposes fetch functions and an optional `main()` for CLI use.
Consuming projects (e.g., `~/code/co-data-skimmer`) import connectors and handle
their own caching via `store.py` (DuckDB + parquet).

```python
from datasources.census import fetch_year, clean, YEARS
from datasources._http import make_session

session = make_session()
df = fetch_year(2023, api_key, session)
df = clean(df)
```

## Reuse pattern for new browser projects

See `~/code/co-data-skimmer/efficient-data-connector-reuse.md` for the full playbook.
Short version: copy co-data-skimmer's `store.py`, frontends, and deploy infra; only
`collect.py` changes to import a different connector.

---

## Plan: Generalize census.py for variable and geography selection

**Current state:** `census.py` fetches a hardcoded set of 12 demographic variables at the
state level for ACS 1-year. Variables, geography, and survey type are all fixed in code.

**Goal:** Make variables, geography, and survey type selectable without breaking the existing
simple use case.

### Phase 1 — Parameterize geography

Add `for_clause` and optional `in_clause` parameters to `fetch_year()`:

```python
def fetch_year(year, api_key, session,
               for_clause="state:*",   # e.g. "county:*", "tract:*"
               in_clause=None):        # e.g. "state:08" (required for tracts)
```

Add geography constants as a reference:

```python
GEO = {
    "states":   ("state:*", None),
    "counties": ("county:*", None),
    "co_tracts": ("tract:*", "state:08"),   # Colorado example
}
```

### Phase 2 — Variable profiles

Replace the hardcoded `VARIABLES` list with named profiles. Current variables become
the "demographic" profile. Add others covering economic, housing, social topics.

```python
PROFILES = {
    "demographic": ["B01003_001E", "B01002_001E", ...],   # current default
    "economic":    ["B19013_001E", "B23025_004E", ...],   # income, employment
    "education":   ["B15003_001E", "B15003_022E", ...],   # attainment
    "housing":     ["B25001_001E", "B25003_002E", ...],   # units, tenure
}

def fetch_year(year, api_key, session,
               for_clause="state:*", in_clause=None,
               variables=None,    # explicit list overrides profile
               profile="demographic"):
    vars = variables or PROFILES[profile]
```

Caller can pass a raw variable list or a named profile. Default behavior unchanged.

### Phase 3 — Survey type (acs1 vs acs5)

ACS 5-year (`acs5`) covers smaller geographies (tracts, block groups) that 1-year
(`acs1`) doesn't publish. Add a `survey` parameter:

```python
BASE_URL = "https://api.census.gov/data/{year}/acs/{survey}"

def fetch_year(year, api_key, session, ..., survey="acs1"):
    url = BASE_URL.format(year=year, survey=survey)
```

Note: not all years/geographies are available for every survey type. The Census API
returns a clear error when a combination isn't supported.

### Phase 4 — Variable discovery

The Census publishes a machine-readable variable list for each survey/year:
`https://api.census.gov/data/{year}/acs/{survey}/variables.json`

Add a `list_variables()` function that fetches this and returns a searchable DataFrame:

```python
def list_variables(year: int, session, survey="acs1") -> pd.DataFrame:
    """Return DataFrame of all available variables with codes and labels."""
```

This feeds a `--list-variables` command in consuming projects, so users can discover
variable codes without reading Census documentation.

### Implementation order

1. Phase 1 (geography) — smallest change, immediately useful for state vs. county
2. Phase 2 (profiles) — enables thematic slicing without free-form variable codes
3. Phase 3 (survey type) — unlocks tract-level data (needs acs5)
4. Phase 4 (discovery) — quality-of-life; implement when building the browser UI

### Key Census API constraints

- Free API key required: https://api.census.gov/data/key_signup.html
- ACS 1-year (acs1): geographies with population ≥ 65,000 only; 2005–present
- ACS 5-year (acs5): all geographies down to block group; 2009–present
- ACS 1-year 2020 was not released (COVID data quality) — skip that year
- Tract-level requires `in=state:XX` clause; cannot request all tracts nationally in one call
- Rate limits are generous but add `time.sleep(0.3)` between year iterations
