# Top US Public Data APIs

## Top 5

### 1. US Census Bureau API
- **Base URL:** `https://api.census.gov/data/`
- **Key required:** Yes (free) — https://api.census.gov/data/key_signup.html
- **What it covers:** Population, demographics, economic surveys — ACS, Decennial Census, Economic Census. State, county, zip-code, and tract level.
- **Highlights:** Median income, poverty rates, education, housing, race/ethnicity, migration. The single most comprehensive source for US socioeconomic data.

### 2. Bureau of Labor Statistics (BLS) API
- **Base URL:** `https://api.bls.gov/publicAPI/v2/`
- **Key required:** Optional (free) — https://data.bls.gov/registrationEngine/
- **What it covers:** Employment, unemployment, wages, inflation (CPI), productivity. National, state, and metro-area level.
- **Highlights:** LAUS state unemployment, CES nonfarm payrolls by sector, CPI-U, Producer Price Index. Returns 200 even on errors — always check `result["status"]`.

### 3. Federal Reserve Economic Data (FRED) API
- **Base URL:** `https://fred.stlouisfed.org/docs/api/fred/`
- **Python SDK:** `fredapi`
- **Key required:** Yes (free) — https://fred.stlouisfed.org/docs/api/api_key.html
- **What it covers:** 800,000+ economic time series: GDP, interest rates, money supply, housing prices, exchange rates, banking.
- **Highlights:** Best single source for macroeconomic time series. Covers Federal Reserve, BEA, BLS, and many international series in one place.

### 4. Data.gov / CKAN API
- **Base URL:** `https://catalog.data.gov/api/3/`
- **Key required:** No
- **What it covers:** Catalog of 300,000+ federal datasets across 100+ agencies — agriculture, climate, health, transportation, energy, finance, and more.
- **Highlights:** Use the CKAN search API to discover datasets programmatically. Each dataset entry includes direct download URLs for CSV, JSON, and other formats. A discovery layer, not a data API itself.

### 5. CDC / data.cdc.gov (Socrata SODA API)
- **Base URL:** `https://data.cdc.gov/resource/`
- **Key required:** No (optional app token for higher rate limits)
- **What it covers:** Public health outcomes — mortality, natality, cancer incidence, chronic disease, environmental health, COVID.
- **Highlights:** Standard Socrata API with filtering (`$where`), ordering, and pagination. Leading causes of death (bi63-dtpu), vaccination rates, opioid overdose data. Some datasets require a data use agreement.

---

## Honorable Mentions

| API | Coverage | Key Required |
|-----|----------|--------------|
| **EPA AQS** (`aqs.epa.gov/aqsweb/airdata/`) | Air quality index, pollutant concentrations — county level, annual summaries available as direct CSV downloads | No |
| **EIA API** (`api.eia.gov`) | Energy: electricity generation, natural gas, petroleum, renewables — national, state, and plant level | Yes (free) |
| **SEC EDGAR** (`efts.sec.gov/LATEST/`) | Public company financial filings — 10-K, 10-Q, 8-K, proxy statements | No |
| **OpenFEMA** (`www.fema.gov/api/open/`) | Disaster declarations, NFIP flood insurance, individual assistance by county | No |
| **USASpending API** (`api.usaspending.gov`) | Federal contracts, grants, and loans by agency, recipient, and geography | No |
