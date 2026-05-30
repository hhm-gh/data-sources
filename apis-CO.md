# Colorado Public Data Sources

## Official State Portal

### Colorado Information Marketplace
- **URL:** `https://data.colorado.gov`
- **API:** Socrata SODA (same as data.cdc.gov) — no key required
- **What it covers:** Hundreds of datasets across all state agencies. First place to look for anything Colorado-specific.

---

## By Topic

### Demographics & Economy

**DOLA — Dept. of Local Affairs**
- **URL:** `https://dola.colorado.gov/demog`
- **Key required:** No
- **What it covers:** Official state population estimates and forecasts by county; housing and energy data. CSV downloads.

**Colorado Dept. of Revenue**
- **URL:** `https://tax.colorado.gov`
- **Key required:** No
- **What it covers:** Retail sales tax statistics, income tax data by county. Downloadable reports.

---

### Labor & Employment

**CDLE — Dept. of Labor & Employment**
- **URL:** `https://lmigateway.coworkforce.com`
- **Key required:** No
- **What it covers:** Colorado-specific labor market data, unemployment claims, wage surveys. More granular than BLS for in-state use.

---

### Health

**CDPHE — Dept. of Public Health & Environment**
- **URL:** `https://cdphe.colorado.gov`
- **Key required:** No
- **What it covers:** Vital statistics, death records, disease surveillance. Many datasets also on data.colorado.gov via SODA API.

---

### Education

**CDE — Dept. of Education**
- **URL:** `https://www.cde.state.co.us`
- **Key required:** No
- **What it covers:** School enrollment, performance, graduation rates by district. Downloadable CSVs.

---

### Natural Resources

**COGCC — Oil & Gas Conservation Commission**
- **URL:** `https://cogcc.state.co.us`
- **Key required:** No
- **What it covers:** Well permits, production data, spill reports. Has a REST API.

**CDSS — Division of Water Resources**
- **URL:** `https://dwr.state.co.us`
- **API docs:** `https://dwr.state.co.us/rest/get/help`
- **Key required:** No
- **What it covers:** Water rights, streamflow, diversion records. Well-documented REST API.

---

### Transportation

**CDOT — Dept. of Transportation**
- **URL:** `https://data.colorado.gov` (Transportation category)
- **Key required:** No
- **What it covers:** Traffic counts, crash data, road conditions.

---

### Criminal Justice

**CBI — Bureau of Investigation**
- **URL:** `https://cbi.colorado.gov`
- **Key required:** No
- **What it covers:** Crime statistics by county and agency. Annual reports and CSV downloads.

---

## Most API-Friendly

| Source | API Type | Key |
|--------|----------|-----|
| data.colorado.gov | Socrata SODA | No |
| CDSS Water (dwr.state.co.us/rest) | REST | No |
| COGCC Oil & Gas | REST | No |
