# Phase 1: Project Specification, Hypotheses & Methodology

## 1. Core Research Question

> **"How much of the yield-to-maturity on US corporate bonds is explained by expected inflation and tax policy, after accounting for the risk-free rate and credit risk?"**

---

## 2. Scope, Format & Tools

- **Time Range:** January 1982 – Present (monthly panel, >40 years). Starting in January 1982 captures the start of the Cleveland Fed 10-year expected inflation series (`EXPINF10YR`), spans the tail of the Volcker disinflation, the Great Moderation, the 2008 GFC, the ZLB/QE era, the 2021–2023 inflation surge, and five major federal tax legislation cycles (1986, 1993, 2001/2003, 2013, 2017).
- **Output Format:**
  - Reproducible Python data & econometric pipeline (`pandas`, `numpy`, `statsmodels`, `scipy`)
  - Interactive Plotly charts + Streamlit / standalone HTML dashboard (Phase 5)
  - Clean versioned datasets (`data/processed/monthly_dataset.csv` and `.parquet`)

---

## 3. Pre-Registered Hypotheses (Written Before Data Inspection)

Writing down directional expectations prior to estimation prevents post-hoc storytelling:

1. **H1 — Fisher Effect in Treasury Yields:** Higher 10-year expected inflation raises 10-year Treasury yields roughly one-for-one ($\beta \approx 1.0$) in long-run levels / error-correction specifications, even after controlling for the federal funds rate. In short-run monthly first differences, pass-through may be less than one due to term-premium variation and gradual monetary policy adjustment.
2. **H2 — Inflation Pass-Through to Corporate YTM:** Expected inflation affects corporate YTM primarily through the risk-free Treasury yield rather than through credit spreads. Conditional on the Treasury yield and cyclical controls, expected inflation should have a small residual effect on credit spreads (near zero, or slightly negative in moderate-inflation expansions as nominal debt burdens erode, offset by positive co-movement during stagflationary stress).
3. **H3 — Tax Policy Channels:**
   - **Treasury vs. Corporate Federal Personal Tax Symmetry:** Federal *personal* income taxes apply to both Treasury and corporate coupon interest (whereas *state/local* taxes exempt Treasuries). Therefore, changes in top federal personal marginal rates should *not* mechanically create a direct federal tax spread wedge between corporate bonds and Treasuries, though they may shift equilibrium rates through relative demand across taxable bonds, equities, and tax-exempt municipal bonds.
   - **Corporate Tax Rate & Spread Channel:** Statutory federal *corporate* tax cuts (TRA 1986: 46% → 34%; TCJA 2017: 35% → 21%) reduce the tax shield of debt financing and strengthen after-tax corporate cash flows. Holding macro/credit risk constant, lower statutory corporate tax rates are hypothesized to be associated with narrower credit spreads (or lower debt-supply pressure), with minimal direct effect on Treasury yields once expected inflation and policy rates are controlled for.
   - **Identification Caveat:** Major tax reforms rarely happen in isolation—they coincide with fiscal deficit shifts, business-cycle inflection points, and monetary regimes. Estimated tax coefficients should be interpreted as conditional associations rather than isolated causal effects.
4. **H4 — Credit Risk & Macro Controls:** Credit spreads widen markedly during NBER recessions (`USREC`) and tight financial conditions (`NFCI`), with Baa spreads displaying significantly larger cyclical beta than Aaa spreads.

---

## 4. Data Series Catalog & Assumptions

All macroeconomic and yield series are pulled from public FRED CSV endpoints (`https://fred.stlouisfed.org/graph/fredgraph.csv?id=<SERIES_ID>`).

### A. Corporate Bond Yields & Spreads
| FRED ID | Description | Native Freq | Expected Start | Role |
|---|---|---|---|---|
| `AAA` | Moody's Seasoned Aaa Corporate Bond Yield | Monthly | 1919 | Primary investment-grade corporate YTM |
| `BAA` | Moody's Seasoned Baa Corporate Bond Yield | Monthly | 1919 | Primary lower-IG corporate YTM |
| `BAMLC0A0CM` | ICE BofA US Corporate Index Option-Adjusted Spread (OAS) | Daily | Dec 2023* | Rolling 3-yr public FRED window (ICE licensing limit); short recent OAS check |
| `AAA10Y` | Moody's Seasoned Aaa Corporate Bond Minus 10-Yr Treasury | Daily | Jan 1983 | Cross-check for constructed Aaa spread |
| `BAA10Y` | Moody's Seasoned Baa Corporate Bond Minus 10-Yr Treasury | Daily | Jan 1986 | Cross-check for constructed Baa spread |

### B. Treasury Benchmark Yields & Yield Curve
| FRED ID | Description | Native Freq | Expected Start | Notes / Known Gaps |
|---|---|---|---|---|
| `DGS10` | 10-Year Treasury Constant Maturity | Daily | 1962 | **Primary risk-free benchmark** (continuous; matches 10Y inflation & TIPS) |
| `DGS20` | 20-Year Treasury Constant Maturity | Daily | 1962* | **Gap: Jan 1987 – Sep 1993**; robustness check for longer duration |
| `DGS30` | 30-Year Treasury Constant Maturity | Daily | 1977 | Continuous in FRED (uses Treasury extrapolated 30Y factor during 2002–2006 issuance pause) |
| `DGS3MO`, `DGS1`, `DGS2`, `DGS5` | Short- to medium-term Treasury yields | Daily | 1962–1981 | Full yield curve for Phase 5 high- vs. low-inflation regime chart |

**Maturity-Matching Decision:** Moody's `AAA` and `BAA` indices cover seasoned corporate bonds with roughly 20–30 years remaining maturity. **`DGS10` is selected as the primary risk-free benchmark** for the full 1982–present panel because it is continuous, directly matches the 10-year horizon of `EXPINF10YR`, `T10YIE`, and `DFII10`, and mirrors FRED's official `AAA10Y`/`BAA10Y` spread definitions (verified corr > 0.99998). Full-span **`DGS30`** (continuous in FRED via Treasury extrapolation during 2002–2006) and **`DGS20`** (outside its 1987–1993 gap) serve as long-duration robustness benchmarks alongside curve-slope controls (`slope_10y_2y`, `slope_20y_10y`). Note that FRED's public `BAMLC0A0CM` OAS download is restricted to a rolling 3-year window (`2023-12` onward) under ICE Data Indices licensing.

### C. Inflation Expectations, Realized Inflation & Real Yields
| FRED ID | Description | Native Freq | Expected Start | Role |
|---|---|---|---|---|
| `EXPINF10YR` | Cleveland Fed 10-Year Expected Inflation | Monthly | Jan 1982 | **Primary expected inflation measure** (full 1982–present span) |
| `MICH` | University of Michigan 1-Year Inflation Expectation | Monthly | Jan 1978 | Robustness check (household survey expectations) |
| `T10YIE` | 10-Year Breakeven Inflation Rate | Daily | Jan 2003 | Robustness check (market-implied expectations, post-2003) |
| `CPIAUCSL` | Consumer Price Index for All Urban Consumers (SA) | Monthly | 1947 | Realized 12-month headline inflation (`cpi_yoy_pct`) |
| `DFII10` | 10-Year TIPS Market Real Yield | Daily | Jan 2003 | Market real-yield cross-check against `DGS10 - EXPINF10YR` |

### D. Monetary Policy, Macro & Credit-Risk Controls
| FRED ID | Description | Native Freq | Expected Start | Role |
|---|---|---|---|---|
| `FEDFUNDS` | Effective Federal Funds Rate | Monthly | 1954 | Monetary policy stance control |
| `USREC` | NBER-Based US Recession Indicator (0/1) | Monthly | 1854 | Business-cycle control |
| `NFCI` | Chicago Fed National Financial Conditions Index | Weekly | Jan 1971 | Exogenous credit/financial-stress control (avoids `Baa - Aaa` mechanical endogeneity) |
| `VIXCLS` | CBOE Volatility Index (VIX) | Daily | Jan 1990 | Market-volatility control (post-1990 robustness) |

### E. US Federal Statutory Tax Rates (`data/raw/us_federal_tax_rates.csv`)
Curated annual table (1980–2026) sourced from Tax Foundation / Tax Policy Center statutory schedules:
- `corp_tax_rate`: Top federal statutory corporate income tax rate (%)
  - 1980–1986: 46.0% | 1987: 40.0% (TRA 1986 transitional blended rate effective July 1, 1987) | 1988–1992: 34.0% | 1993–2017: 35.0% | 2018–2026: 21.0% (TCJA 2017)
- `pers_top_rate`: Top federal statutory marginal individual income tax rate (%)
  - 1980–1981: 70.0% | 1982–1986: 50.0% (ERTA 1981) | 1987: 38.5% | 1988–1990: 28.0% (TRA 1986) | 1991–1992: 31.0% (OBRA 1990) | 1993–2000: 39.6% (OBRA 1993) | 2001: 39.1% | 2002: 38.6% | 2003–2012: 35.0% (EGTRRA/JGTRRA) | 2013–2017: 39.6% (ATRA 2012; note: excludes 3.8% NIIT, tracked separately as `niit_rate`) | 2018–2026: 37.0% (TCJA 2017, made permanent under 2025 reconciliation extension / OBBBA—flagged explicitly in table)
- `niit_rate`: 3.8% Net Investment Income Tax on high-income bond interest starting January 2013 (so `pers_top_eff_interest_rate = pers_top_rate + niit_rate` is also provided for bond-interest accuracy!).
- **Major Tax Reform Step Dummies (both effective `post_*` and enactment `enacted_*` dates):**
  - `post_tra1986` (`1987-01`) / `enacted_tra1986` (`1986-10`): TRA 1986
  - `post_obra1993` (`1993-01`, retroactive) / `enacted_obra1993` (`1993-08`): OBRA 1993
  - `post_jgtrra2003` (`2003-01`) / `enacted_jgtrra2003` (`2003-05`): JGTRRA 2003
  - `post_atra2013` (`2013-01`) / `enacted_atra2013` (`2013-01`): ATRA 2012 + ACA 3.8% NIIT
  - `post_tcja2017` (`2018-01`) / `enacted_tcja2017` (`2017-12`): TCJA 2017

---

## 5. Key Constructed Variables (Phase 3)

All series are aggregated to **Month-Start (`MS`, `YYYY-MM-01`)** using calendar-month arithmetic means for daily and weekly series (matching FRED's convention for monthly `AAA`, `BAA`, `FEDFUNDS`, `EXPINF10YR`).

- **YTM Decomposition (Exact Additive Identity):**
  $$\text{Corporate YTM} = \underbrace{(\text{DGS10} - \text{EXPINF10YR})}_{\text{Ex-Ante 10Y Real Yield}} + \underbrace{\text{EXPINF10YR}}_{\text{Expected Inflation}} + \underbrace{(\text{Corporate YTM} - \text{DGS10})}_{\text{Credit Spread (vs. 10Y)}}$$
- `real_yield_10y_exp = dgs10 - expinf10yr` (ex-ante 10-year real Treasury yield)
- `real_yield_10y_cpi = dgs10 - cpi_yoy_pct` (ex-post 10-year real Treasury yield)
- `spread_aaa_10y = aaa - dgs10` and `spread_baa_10y = baa - dgs10`
- `spread_aaa_20y = aaa - dgs20` and `spread_baa_20y = baa - dgs20` (available outside 1987–1993 gap)
- `baa_aaa_spread = baa - aaa` (default-tier risk pricing; used descriptively and as a separate dependent variable, **not** as an RHS control for `spread_baa_10y` or `spread_aaa_10y` to avoid mechanical endogeneity)
- `term_slope_10y_2y = dgs10 - dgs2` and `term_slope_20y_10y = dgs20 - dgs10`
- `after_tax_aaa_top = aaa * (1 - pers_top_eff_interest_rate / 100)` and `after_tax_baa_top = baa * (1 - pers_top_eff_interest_rate / 100)`

---

## 6. Guardrails for Phase 4 Econometrics

1. **Persistence & Non-Stationarity:** Yield levels and inflation expectations are highly persistent ($I(1)$ or near-unit-root). Every level regression will report **Newey-West HAC standard errors** (e.g., 12-month bandwidth) alongside **first-difference** specifications and **cointegration / error-correction (ECM)** checks.
2. **Avoid Mechanical Endogeneity:** Use exogenous stress controls (`usrec`, `nfci`, `vixcls`) when modeling `spread_aaa_10y` and `spread_baa_10y`, rather than regressing Baa spreads on `baa - aaa`.
3. **Document Non-Fitting Episodes:** Explicitly flag and annotate the 1987 crash, 1998 LTCM, 2001–2002 dot-com/Enron/WorldCom corporate wave, 2008–2009 GFC, 2009–2014 QE, 2020 COVID liquidity shock + Fed corporate bond facilities (SMCCF/PMCCF), and 2022–2023 rapid tightening cycle.
