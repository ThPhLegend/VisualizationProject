# Monthly Dataset Data Dictionary & QA Report

- **Master Panel:** `data/processed/monthly_dataset.csv` (`monthly_dataset.parquet`)
- **Yield Curve Panel:** `data/processed/yield_curve_monthly.csv`
- **Sample Window:** 1982-01-01 to 2026-11-01 (539 months)
- **Additive YTM Identity Check:** PASS (max abs residual: Aaa=1.78e-15, Baa=1.78e-15)
- **Core Column Completeness:** WARN: {'cpi_yoy_pct': 2}
- **FRED Spread Cross-Check:** Aaa corr=0.99998 (MAE=0.0027 pp); Baa corr=0.99999 (MAE=0.0026 pp)
- **TIPS Real Yield Cross-Check:** DGS10-T10YIE vs DFII10 corr=1.00000 (MAE=0.0000 pp, n=287)

## Column Coverage & Summary Statistics

| Column | Non-Null | Missing | First Valid | Last Valid | Min | Median | Max | Description |
|---|---:|---:|---|---|---:|---:|---:|---|
| `aaa` | 539 | 0 | 1982-01 | 2026-11 | 2.14 | 5.79 | 15.27 | Moody's Seasoned Aaa Corporate Bond Yield (%) |
| `baa` | 539 | 0 | 1982-01 | 2026-11 | 3.16 | 6.97 | 17.18 | Moody's Seasoned Baa Corporate Bond Yield (%) |
| `ig_oas` | 36 | 503 | 2023-12 | 2026-11 | 0.75 | 0.84 | 1.11 | ICE BofA US Corporate Index OAS (%) — FRED rolling 3-yr window (Dec 2023+) |
| `fred_aaa10y` | 527 | 12 | 1983-01 | 2026-11 | -0.13 | 1.18 | 2.68 | Moody's Seasoned Aaa Corporate Bond Minus 10-Year Treasury (%) |
| `fred_baa10y` | 491 | 48 | 1986-01 | 2026-11 | 1.29 | 2.13 | 6.01 | Moody's Seasoned Baa Corporate Bond Minus 10-Year Treasury (%) |
| `dgs3mo` | 539 | 0 | 1982-01 | 2026-11 | 0.01 | 3.94 | 14.28 | 3-Month Treasury Constant Maturity Yield (%) |
| `dgs1` | 539 | 0 | 1982-01 | 2026-11 | 0.05 | 4.06 | 14.73 | 1-Year Treasury Constant Maturity Yield (%) |
| `dgs2` | 539 | 0 | 1982-01 | 2026-11 | 0.12 | 4.21 | 14.82 | 2-Year Treasury Constant Maturity Yield (%) |
| `dgs5` | 539 | 0 | 1982-01 | 2026-11 | 0.27 | 4.38 | 14.65 | 5-Year Treasury Constant Maturity Yield (%) |
| `dgs10` | 539 | 0 | 1982-01 | 2026-11 | 0.62 | 4.60 | 14.59 | 10-Year Treasury Constant Maturity Yield (%) — Primary Benchmark |
| `dgs20` | 458 | 81 | 1982-01 | 2026-11 | 1.06 | 4.79 | 14.57 | 20-Year Treasury Constant Maturity Yield (%) — Gap 1987-1993 |
| `dgs30` | 539 | 0 | 1982-01 | 2026-11 | 1.27 | 5.13 | 14.22 | 30-Year Treasury Constant Maturity Yield (%) — Continuous (extrapolated 2002-2006) |
| `expinf10yr` | 539 | 0 | 1982-01 | 2026-11 | 1.16 | 2.49 | 6.20 | Cleveland Fed 10-Year Expected Inflation (%) — Primary |
| `mich` | 538 | 1 | 1982-01 | 2026-10 | 0.40 | 3.00 | 6.60 | University of Michigan 1-Year Expected Inflation (%) |
| `t10yie` | 287 | 252 | 2003-01 | 2026-11 | 0.25 | 2.24 | 2.88 | 10-Year Breakeven Inflation Rate (%) — Post-2003 |
| `cpiaucsl` | 538 | 1 | 1982-01 | 2026-11 | 94.40 | 188.55 | 337.48 | Consumer Price Index for All Urban Consumers (SA, Index 1982-84=100) |
| `dfii10` | 287 | 252 | 2003-01 | 2026-11 | -1.07 | 1.09 | 2.89 | 10-Year TIPS Market Real Yield (%) — Post-2003 |
| `fedfunds` | 539 | 0 | 1982-01 | 2026-11 | 0.05 | 3.97 | 14.94 | Effective Federal Funds Rate (%) |
| `usrec` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 0.00 | 1.00 | NBER-Based US Recession Indicator (0/1) |
| `nfci` | 539 | 0 | 1982-01 | 2026-11 | -1.09 | -0.46 | 3.45 | Chicago Fed National Financial Conditions Index (tighter > 0) |
| `vixcls` | 443 | 96 | 1990-01 | 2026-11 | 10.13 | 17.66 | 62.67 | CBOE Volatility Index (VIX) — Post-1990 |
| `cpi_yoy_pct` | 537 | 2 | 1982-01 | 2026-11 | -1.96 | 2.80 | 8.98 | Realized 12-month headline CPI inflation (% YoY, from CPIAUCSL) |
| `year` | 539 | 0 | 1982-01 | 2026-11 | 1982.00 | 2004.00 | 2026.00 | Calendar year |
| `corp_tax_rate` | 539 | 0 | 1982-01 | 2026-11 | 21.00 | 35.00 | 46.00 | Top US federal statutory corporate income tax rate (%) |
| `pers_top_rate` | 539 | 0 | 1982-01 | 2026-11 | 28.00 | 37.00 | 50.00 | Top US federal statutory marginal personal income tax rate (%) |
| `niit_rate` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 0.00 | 3.80 | ACA Net Investment Income Tax rate on high-income bond interest (%, 3.8% from 2013) |
| `tax_regime_label` | 539 | 0 | 1982-01 | 2026-11 | — | — | — | Statutory federal tax regime label |
| `pers_top_eff_interest_rate` | 539 | 0 | 1982-01 | 2026-11 | 28.00 | 39.60 | 50.00 | Top federal statutory tax rate on bond interest (pers_top_rate + niit_rate, %) |
| `d_corp_tax_rate` | 539 | 0 | 1982-01 | 2026-11 | -14.00 | 0.00 | 1.00 | Month-over-month change in statutory corporate tax rate (pp) |
| `d_pers_top_rate` | 539 | 0 | 1982-01 | 2026-11 | -20.00 | 0.00 | 8.60 | Month-over-month change in top personal marginal tax rate (pp) |
| `d_pers_top_eff_rate` | 539 | 0 | 1982-01 | 2026-11 | -20.00 | 0.00 | 8.60 | Month-over-month change in top effective personal rate on bond interest (pp) |
| `post_tra1986` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 1.00 | 1.00 | Step dummy = 1 from 1987-01 onward (TRA 1986 effective) |
| `enacted_tra1986` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 1.00 | 1.00 | Step dummy = 1 from 1986-10 onward (TRA 1986 enacted) |
| `post_obra1993` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 1.00 | 1.00 | Step dummy = 1 from 1993-01 onward (OBRA 1993 effective) |
| `enacted_obra1993` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 1.00 | 1.00 | Step dummy = 1 from 1993-08 onward (OBRA 1993 enacted) |
| `post_jgtrra2003` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 1.00 | 1.00 | Step dummy = 1 from 2003-01 onward (JGTRRA 2003 effective) |
| `enacted_jgtrra2003` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 1.00 | 1.00 | Step dummy = 1 from 2003-05 onward (JGTRRA 2003 enacted) |
| `post_atra2013` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 0.00 | 1.00 | Step dummy = 1 from 2013-01 onward (ATRA 2012 + NIIT effective) |
| `enacted_atra2013` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 0.00 | 1.00 | Step dummy = 1 from 2013-01 onward (ATRA 2012 + NIIT enacted) |
| `post_tcja2017` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 0.00 | 1.00 | Step dummy = 1 from 2018-01 onward (TCJA 2017 effective) |
| `enacted_tcja2017` | 539 | 0 | 1982-01 | 2026-11 | 0.00 | 0.00 | 1.00 | Step dummy = 1 from 2017-12 onward (TCJA 2017 enacted) |
| `spread_aaa_10y` | 539 | 0 | 1982-01 | 2026-11 | -0.13 | 1.17 | 2.68 | Moody's Aaa yield minus 10Y Treasury yield (pp) — Primary Aaa spread |
| `spread_baa_10y` | 539 | 0 | 1982-01 | 2026-11 | 1.29 | 2.12 | 6.01 | Moody's Baa yield minus 10Y Treasury yield (pp) — Primary Baa spread |
| `spread_aaa_20y` | 458 | 81 | 1982-01 | 2026-11 | -0.15 | 0.82 | 1.87 | Moody's Aaa yield minus 20Y Treasury yield (pp) — Robustness (gap 1987-1993) |
| `spread_baa_20y` | 458 | 81 | 1982-01 | 2026-11 | 1.04 | 1.76 | 5.25 | Moody's Baa yield minus 20Y Treasury yield (pp) — Robustness (gap 1987-1993) |
| `spread_aaa_30y` | 539 | 0 | 1982-01 | 2026-11 | -0.15 | 0.76 | 2.18 | Moody's Aaa yield minus 30Y Treasury yield (pp) — Full-span long-end robustness |
| `spread_baa_30y` | 539 | 0 | 1982-01 | 2026-11 | 1.04 | 1.71 | 5.56 | Moody's Baa yield minus 30Y Treasury yield (pp) — Full-span long-end robustness |
| `baa_aaa_spread` | 539 | 0 | 1982-01 | 2026-11 | 0.43 | 0.92 | 3.38 | Moody's Baa minus Aaa corporate yield (pp) — Default-tier spread |
| `real_yield_10y_exp` | 539 | 0 | 1982-01 | 2026-11 | -0.72 | 2.16 | 8.70 | Ex-ante 10Y real Treasury yield: DGS10 - EXPINF10YR (%) |
| `real_yield_10y_cpi` | 537 | 2 | 1982-01 | 2026-11 | -6.44 | 2.14 | 9.39 | Ex-post 10Y real Treasury yield: DGS10 - CPI YoY (%) |
| `real_yield_10y_mich` | 538 | 1 | 1982-01 | 2026-10 | -3.38 | 1.57 | 10.12 | Survey-implied 10Y real yield: DGS10 - MICH (%) |
| `real_yield_10y_breakeven` | 287 | 252 | 2003-01 | 2026-11 | -1.07 | 1.09 | 2.89 | Market-implied 10Y real yield: DGS10 - T10YIE (%) |
| `real_aaa_exp` | 539 | 0 | 1982-01 | 2026-11 | 0.79 | 3.52 | 9.21 | Ex-ante real Aaa corporate yield: AAA - EXPINF10YR (%) |
| `real_baa_exp` | 539 | 0 | 1982-01 | 2026-11 | 1.52 | 4.41 | 11.32 | Ex-ante real Baa corporate yield: BAA - EXPINF10YR (%) |
| `slope_10y_2y` | 539 | 0 | 1982-01 | 2026-11 | -0.93 | 0.83 | 2.83 | Treasury yield curve slope: 10Y minus 2Y (pp) |
| `slope_10y_3m` | 539 | 0 | 1982-01 | 2026-11 | -1.73 | 1.58 | 4.15 | Treasury yield curve slope: 10Y minus 3M (pp) |
| `slope_20y_10y` | 458 | 81 | 1982-01 | 2026-11 | -0.30 | 0.40 | 1.06 | Long-end Treasury slope: 20Y minus 10Y (pp) |
| `after_tax_dgs10_top` | 539 | 0 | 1982-01 | 2026-11 | 0.37 | 2.90 | 7.30 | After-tax 10Y Treasury yield at top federal bracket (%) |
| `after_tax_aaa_top` | 539 | 0 | 1982-01 | 2026-11 | 1.27 | 3.72 | 7.63 | After-tax Aaa corporate yield at top federal bracket (%) |
| `after_tax_baa_top` | 539 | 0 | 1982-01 | 2026-11 | 1.87 | 4.40 | 8.59 | After-tax Baa corporate yield at top federal bracket (%) |
| `era` | 539 | 0 | 1982-01 | 2026-11 | — | — | — | Macroeconomic/policy era label |
| `expinf_regime` | 539 | 0 | 1982-01 | 2026-11 | — | — | — | 10Y expected inflation regime bucket (<2.5%, 2.5-4.0%, >=4.0%) |
| `cpi_regime` | 539 | 0 | 1982-01 | 2026-11 | — | — | — | Realized CPI YoY inflation regime bucket (<2.5%, 2.5-4.0%, >=4.0%) |

## Known Partial-Coverage / Gap Notes

- `dgs20` (and `spread_*_20y`, `slope_20y_10y`): Discontinued by Treasury from Jan 1987 through Sep 1993 (81 missing months).
- `dgs30` (and `spread_*_30y`): Continuous across all 539 months (`1982-01` to `2026-11`); Treasury published extrapolated 30Y factors during the Feb 2002–Feb 2006 issuance hiatus.
- `cpiaucsl` / `cpi_yoy_pct`: Missing `2025-10` in raw BLS/FRED `CPIAUCSL` (1 missing index month -> 2 missing YoY months: `2025-10` and `2026-10`). Kept un-imputed.
- `mich`: Ends `2026-10` (1-month publication lag vs. Nov 2026 bond yields).
- `vixcls`: Starts Jan 1990 (96 missing months prior to 1990).
- `ig_oas` (`BAMLC0A0CM`): Restricted to a rolling 3-year public window on FRED (`2023-12` to `2026-11`, 36 months) due to ICE Data Indices licensing.
- `t10yie` and `dfii10`: Start Jan 2003 (287 months; used for post-2003 market-based robustness checks).
- `fred_aaa10y` starts Jan 1983 (527 months); `fred_baa10y` starts Jan 1986 (491 months) — both validate our constructed `spread_aaa_10y` and `spread_baa_10y` with corr > 0.99998.
