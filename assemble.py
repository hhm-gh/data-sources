"""
Assemble state-level sources into a single state × year panel dataset.
Outputs:
  data/panel.parquet   — analysis-ready flat file
  data/panel.duckdb    — queryable DuckDB database

Sources joined:
  census_demo.parquet    state × year  demographics (population, income, education…)
  bls_national.parquet   year          national employment, CPI, payrolls
  fred_indicators.parquet year         GDP, PCE, fed funds rate, treasury, unemployment

Note: cdc_mortality.parquet (state × year × cause) and epa_aqi.parquet (county × year)
have different granularity — query them directly rather than flattening into this panel.

Final schema:
  fips_state, state_name, state_abbr, year
  + demographics:  population, median_age, median_household_income,
                   poverty_rate, bachelors_or_higher, noncitizen_share
  + national macro: unemployment_rate (BLS), cpi_all_items, nonfarm_payrolls_000s,
                    real_gdp_bil, pce_price_index, fed_funds_rate, treasury_10yr

Usage:
  uv run assemble.py
"""

import pandas as pd
import duckdb
from pathlib import Path

DATA = Path("data")

FIPS_TO_ABBR = {
    "01":"AL","02":"AK","04":"AZ","05":"AR","06":"CA","08":"CO","09":"CT",
    "10":"DE","11":"DC","12":"FL","13":"GA","15":"HI","16":"ID","17":"IL",
    "18":"IN","19":"IA","20":"KS","21":"KY","22":"LA","23":"ME","24":"MD",
    "25":"MA","26":"MI","27":"MN","28":"MS","29":"MO","30":"MT","31":"NE",
    "32":"NV","33":"NH","34":"NJ","35":"NM","36":"NY","37":"NC","38":"ND",
    "39":"OH","40":"OK","41":"OR","42":"PA","44":"RI","45":"SC","46":"SD",
    "47":"TN","48":"TX","49":"UT","50":"VT","51":"VA","53":"WA","54":"WV",
    "55":"WI","56":"WY",
}


def load() -> dict[str, pd.DataFrame]:
    return {
        "census": pd.read_parquet(DATA / "census_demo.parquet"),
        "bls":    pd.read_parquet(DATA / "bls_national.parquet"),
        "fred":   pd.read_parquet(DATA / "fred_indicators.parquet"),
    }


def build_spine(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Cartesian product of all states × all years from the Census data."""
    states = tables["census"][["fips_state", "state_name"]].drop_duplicates()
    years = pd.DataFrame({"year": sorted(tables["census"]["year"].unique())})
    spine = states.merge(years, how="cross")
    spine["state_abbr"] = spine["fips_state"].map(FIPS_TO_ABBR)
    return spine.sort_values(["fips_state", "year"]).reset_index(drop=True)


def join_all(spine: pd.DataFrame, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    key = ["fips_state", "year"]

    demo_cols = [
        "population", "median_age", "median_household_income",
        "poverty_rate", "bachelors_or_higher", "noncitizen_share",
    ]
    panel = spine.merge(tables["census"][key + demo_cols], on=key, how="left")

    # BLS and FRED are national series — join on year only
    panel = panel.merge(tables["bls"], on="year", how="left")
    panel = panel.merge(tables["fred"], on="year", how="left")

    return panel


def coverage_report(df: pd.DataFrame) -> None:
    print("\nCoverage (% non-null by column):")
    total = len(df)
    skip = {"fips_state", "state_name", "state_abbr", "year"}
    for col in (c for c in df.columns if c not in skip):
        pct = df[col].notna().sum() / total * 100
        bar = "#" * int(pct / 5)
        print(f"  {col:<35s} {pct:5.1f}%  {bar}")


def main():
    print("Loading source files...")
    tables = load()

    print("Building spine...")
    spine = build_spine(tables)
    print(f"  {len(spine)} rows ({spine['fips_state'].nunique()} states × {spine['year'].nunique()} years)")

    print("Joining all tables...")
    panel = join_all(spine, tables)

    coverage_report(panel)

    ordered = [
        "fips_state", "state_name", "state_abbr", "year",
        "population", "median_age", "median_household_income",
        "poverty_rate", "bachelors_or_higher", "noncitizen_share",
        "unemployment_rate", "cpi_all_items", "nonfarm_payrolls_000s",
        "real_gdp_bil", "pce_price_index", "fed_funds_rate", "treasury_10yr",
    ]
    panel = panel[[c for c in ordered if c in panel.columns]]

    out_parquet = DATA / "panel.parquet"
    panel.to_parquet(out_parquet, index=False)
    print(f"\nSaved {len(panel)} rows × {len(panel.columns)} cols → {out_parquet}")

    out_db = DATA / "panel.duckdb"
    out_db.unlink(missing_ok=True)
    con = duckdb.connect(str(out_db))
    con.execute("CREATE TABLE panel AS SELECT * FROM panel")
    con.close()
    print(f"Saved DuckDB → {out_db}")

    print("\nSample (California):")
    ca = panel[panel["state_abbr"] == "CA"][[
        "year", "population", "median_household_income",
        "poverty_rate", "bachelors_or_higher", "unemployment_rate",
    ]]
    print(ca.to_string(index=False))


if __name__ == "__main__":
    main()
