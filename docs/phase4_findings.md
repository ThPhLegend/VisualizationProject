# Phase 4: Empirical Findings, Robustness & Caveats (1982–2026)

> **Core Question:** *How much of the yield-to-maturity on US corporate bonds is explained by expected inflation and tax policy, after accounting for the risk-free rate and credit risk?*

All results below are generated reproducibly by `src/analyze.py` on the **539-month panel (`1982-01` to `2026-11`)** stored in `data/processed/monthly_dataset.parquet`. Machine-readable output tables live in `outputs/phase4/`, and exploratory interactive HTML charts live in `outputs/phase4/eda/`.

---

## 1. Executive Summary (Direct Answer to Core Question)

1. **Over the full 44-year sample (1982–2026), almost all variation in corporate bond YTM is driven by the risk-free rate—specifically ex-ante real yields (~65–70%) and expected inflation (~36–39%)—not credit spreads or federal tax rates.**
   - Exact covariance decomposition of `Var(YTM) = Cov(YTM, Real) + Cov(YTM, ExpInf) + Cov(YTM, Spread)`:
     - **Moody's Baa YTM:** **65.0%** ex-ante 10Y real yield, **35.7%** 10Y expected inflation, **−0.7%** credit spread.
     - **Moody's Aaa YTM:** **70.5%** ex-ante 10Y real yield, **38.7%** 10Y expected inflation, **−9.2%** credit spread.
     - *(Credit spreads carry a slightly negative long-horizon covariance share because spreads were wider during the low-rate 2008–2019 ZLB/QE era than during the high-rate 1980s.)*
2. **Expected inflation enters corporate YTM almost entirely through Treasury yields, not by widening credit spreads.**
   - In monthly **first differences** ($\Delta \text{DGS10} \sim \Delta \text{EXPINF10YR} + \Delta \text{FEDFUNDS}$), a +1 pp jump in 10-year expected inflation raises 10-year Treasury yields by **`+1.18` pp** (95% CI: `[1.01, 1.35]`)—close to 1-for-1 Fisher pass-through.
   - Once the 10-year Treasury yield (`dgs10`) is controlled for, expected inflation has **no statistically significant direct positive effect** on corporate YTM (`-0.14` pp, $p = 0.469$ for Baa; `-0.07` pp, $p = 0.614$ for Aaa). In spread regressions, higher expected inflation is associated with **narrower** credit spreads (`-0.47` pp for Baa, `-0.40` pp for Aaa, $p < 0.0001$), reflecting both real debt-burden erosion and slightly less-than-1-for-1 short-run pass-through (`dgs10` slope `0.88` in levels, `0.61` in 1M changes).
3. **Tax policy shows up in corporate credit spreads in levels—especially statutory corporate tax rates—but explains only a tiny fraction (`< 0.5` pp incremental $R^2$) of total YTM variance and weakens sharply in 12-month differences.**
   - Holding expected inflation, recession status, financial conditions (`NFCI`), and curve slope constant, a **1 pp lower statutory corporate tax rate** is associated with **`−3.4` bps** narrower Baa spreads ($t = 4.39$, $p < 0.0001$) and **`−2.4` bps** narrower Aaa spreads ($t = 3.39$, $p = 0.0007$)—implying roughly **−48 bps (Baa)** and **−33 bps (Aaa)** for a TCJA-sized 14 pp corporate cut.
   - That level relationship holds across 10Y, 20Y, and 30Y Treasury benchmarks, with VIX added (1990+), and across Post-GFC and Pre-COVID subsamples—**but disappears in 12-month differences** (`p = 0.629`) and adds only **`+0.48%` incremental $R^2$** to total Baa YTM (`0.9818 → 0.9866`) and **`+0.20%`** to Aaa YTM (`0.9901 → 0.9921`).
   - In 12-month differences of 10Y Treasury yields, both corporate (`p = 0.360`) and personal (`p = 0.788`) tax rates are statistically zero, confirming tax policy does not directly move Treasury yields.

---

## 2. Hypothesis Scorecard (Pre-Registered in Phase 1)

| Hypothesis | Verdict | Evidence Summary |
|---|---|---|
| **H1 — Fisher Effect in Treasuries** ($\beta \approx 1.0$) | **Nuanced Support** | **1M first differences:** $\hat{\beta} = 1.183$ (SE `0.087`) and **post-2003 10Y breakeven `T10YIE`:** $\hat{\beta} = 0.722$ (95% CI includes `1.0`). **Full-sample levels with `EXPINF10YR`:** $\hat{\beta} = 2.573$ ($p < 0.0001$ vs. `1.0`) because secular declines in $r^*$ and $\pi^e$ moved together from 1982–2020 *and* the Cleveland Fed model uses Treasury yields as an input. |
| **H2 — Inflation Enters via Treasuries, Not Spreads** | **Confirmed** | Conditional on `dgs10`, `expinf10yr` is insignificant in both Baa (`p = 0.469`) and Aaa (`p = 0.614`) YTM. In spread models, `expinf10yr` has a robust negative slope (`-0.47` pp Baa, `-0.40` pp Aaa). |
| **H3 — Corporate Tax Rate in Spreads; Personal Tax Symmetry; Zero Tax Effect in Treasuries** | **Partially Confirmed (Level Only)** | `corp_tax_rate` is positive and highly stable across level spread specs (`+3.1` to `+3.4` bps/pp for Baa; `+2.1` to `+2.4` bps/pp for Aaa). `pers_top_eff_interest_rate` is insignificant for Aaa spreads (`p = 0.333`, supporting federal personal tax symmetry) and modestly positive for Baa (`+1.7` bps/pp, `p = 0.0058`). Neither survives 12M differencing, and incremental YTM $R^2$ is `< 0.5%`. |
| **H4 — Cyclical Credit Risk (Baa > Aaa Sensitivity)** | **Strongly Confirmed** | `NFCI` tightening raises Baa spreads by **`+0.65` pp** per unit ($t = 7.47$, $p < 0.0001$) vs. **`+0.13` pp** for Aaa ($t = 1.96$, $p = 0.049$) — a **5× larger** credit-stress beta for Baa. |

---

## 3. Descriptive Comparisons

### A. Yields & Spreads by Inflation Regime (`descriptive_inflation_regimes.csv`)

| Scheme | Regime | Months | Rec % | Aaa (%) | Baa (%) | 10Y Tsy (%) | Exp Inf (%) | Ex-Ante Real (%) | Aaa Sprd (pp) | Baa Sprd (pp) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **10Y Exp Inf** | Low (`<2.5%`) | 274 | 7.7% | 4.51 | 5.51 | 3.04 | 1.97 | 1.07 | 1.47 | 2.48 |
| **10Y Exp Inf** | Moderate (`2.5–4.0%`) | 193 | 7.3% | 7.57 | 8.43 | 6.42 | 3.21 | 3.21 | 1.15 | 2.01 |
| **10Y Exp Inf** | High (`>=4.0%`) | 72 | 16.7% | 11.59 | 13.06 | 10.87 | 4.81 | 6.06 | 0.72 | 2.20 |
| **Realized CPI** | Low (`<2.5%`) | 215 | 5.6% | 5.16 | 6.21 | 3.64 | 2.20 | 1.44 | 1.53 | 2.57 |
| **Realized CPI** | Moderate (`2.5–4.0%`) | 214 | 4.2% | 7.05 | 7.94 | 5.88 | 2.98 | 2.89 | 1.17 | 2.06 |
| **Realized CPI** | High (`>=4.0%`) | 108 | 24.1% | 8.34 | 9.55 | 7.45 | 3.60 | 3.85 | 0.89 | 2.10 |

- Notice the sharp contrast: moving from Low to High 10Y expected inflation lifts Baa YTM by **+7.55 pp** (`5.51% → 13.06%`), of which **+7.83 pp** comes from the 10Y Treasury (`+2.83` pp expected inflation + `+4.99` pp real yield) while Baa credit spreads actually *decline* slightly (`-0.28` pp).

### B. Before vs. After Major Tax Reforms (`±12` Months, `descriptive_tax_events.csv`)

| Reform | Event Date (Type) | Corp Tax Pre → Post | Pers+NIIT Pre → Post | $\Delta$ 10Y Tsy (pp) | $\Delta$ Baa Spread (pp) | $\Delta$ Aaa Spread (pp) |
|---|---|---:|---:|---:|---:|---:|
| **TRA 1986** | `1987-01` (effective) | 46.0% → 40.0% | 50.0% → 38.5% | `+0.70*` | **`−0.52***`** | **`−0.35***`** |
| **OBRA 1993** | `1993-01` (effective) | 34.0% → 35.0% | 31.0% → 39.6% | `−1.14***` | `+0.09` | `+0.22*` |
| **OBRA 1993** | `1993-08` (enacted) | 34.6% → 35.0% | 36.0% → 39.6% | `−0.10` | `−0.38***` | `−0.32***` |
| **JGTRRA 2003** | `2003-05` (enacted) | 35.0% → 35.0% | 37.4% → 35.0% | `−0.15` | `−0.83***` | `−0.58***` |
| **ATRA 2012 + NIIT** | `2013-01` (eff/enacted) | 35.0% → 35.0% | 35.0% → 43.4% | `+0.55***` | `−0.38***` | `+0.01` |
| **TCJA 2017** | `2018-01` (effective) | 35.0% → 21.0% | 43.4% → 40.8% | `+0.58***` | **`−0.22**`** | **`−0.39***`** |
| **TCJA 2017** | `2017-12` (enacted) | 35.0% → 22.2% | 43.4% → 41.0% | `+0.54***` | **`−0.30***`** | **`−0.44***`** |

*Note: Stars reflect Welch two-sample t-tests (`* p<0.05`, `** p<0.01`, `*** p<0.001`). Event-window shifts reflect concurrent business cycles (e.g., 2003 recovery from the Enron/WorldCom spread peak; 2013 QE3 recovery; 2018 Fed hikes raising DGS10) as well as tax legislation—underscoring why multivariate controls are essential.*

---

## 4. Core Regression & Time-Series Results

All level regressions use **Newey-West HAC standard errors (12 lags)**; 1-month first-difference models use **HAC (6 lags)**.

### A. Key Model Comparison (`regression_coefficients.csv`)

| Model | Dep. Var | `dgs10` | `expinf10yr` | `fedfunds` | `corp_tax_rate` | `pers_top_eff` | `nfci` | `usrec` | `slope_10y_2y` | $R^2$ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **M1a** Treasury Fisher (Levels) | `dgs10` | — | **`2.573***`** | `0.072**` | — | — | — | — | — | 0.986 |
| **M1c** Treasury Fisher (1M Diff) | `Δdgs10` | — | **`1.183***`** | `0.169***` | — | — | — | — | — | 0.420 |
| **M1d** Treasury + Tax (12M Diff) | `Δ12 dgs10` | — | **`2.275***`** | `0.111**` | `-0.008` | `-0.003` | `-0.019` | — | — | 0.893 |
| **M2a** Baa Spread (Levels) | `spread_baa_10y` | — | **`-0.467***`** | — | **`0.034***`** | **`0.017**`** | **`0.651***`** | `0.264` | **`0.231***`** | 0.765 |
| **M2b** Aaa Spread (Levels) | `spread_aaa_10y` | — | **`-0.404***`** | — | **`0.024***`** | `0.005` | **`0.125*`** | `0.245` | **`0.145*`** | 0.735 |
| **M2f** Baa Spread (1M Diff) | `Δspread_baa` | — | **`-0.578***`** | — | `0.010*` | `-0.006` | **`0.519***`** | `0.093` | `0.105` | 0.354 |
| **M2g** Baa Spread (12M Diff) | `Δ12 spread_baa` | — | **`-1.055***`** | — | `-0.006` | `0.028` | **`0.790***`** | `0.058` | `0.117*` | 0.701 |
| **M3a** Total Baa YTM (Reduced) | `baa` | — | **`2.175***`** | `-0.008` | **`0.065***`** | `-0.004` | **`0.646***`** | `0.424**` | — | 0.971 |
| **M3c** Total Baa YTM (Cond. 10Y) | `baa` | **`0.880***`** | `-0.137` | — | **`0.035***`** | `0.015**` | **`0.658***`** | `0.268` | `0.236***` | 0.987 |
| **M3d** Total Aaa YTM (Cond. 10Y) | `aaa` | **`0.878***`** | `-0.070` | — | **`0.025***`** | `0.003` | **`0.132*`** | `0.249` | `0.150**` | 0.992 |

### B. Stationarity & Error-Correction Models (`stationarity_adf_tests.csv`, `ecm_and_cointegration.csv`)

- **ADF Unit-Root Diagnostics:** Over this long 44-year span, ADF rejects a strict unit root at 5% for levels (borderline for `expinf10yr` $p = 0.048$ and `dgs30` $p = 0.042$), while all first differences are strongly stationary ($p < 0.0001$). Still, high persistence ($\rho_1 > 0.98$ in yield levels) justifies checking ECM and differenced models.
- **Engle-Granger Cointegration & Error Correction (ECM):** All four long-run specifications exhibit stationary equilibrium residuals ($p < 0.001$) and statistically significant negative error-correction speeds ($\gamma$):
  - **Treasury Fisher (`ECM1`):** $\gamma = -0.071$ ($p = 0.002$) → **9.5-month half-life**; short-run $\Delta\text{EXPINF10YR}$ slope = **`+1.27`** ($p < 0.0001$).
  - **Baa Spread (`ECM2`):** $\gamma = -0.122$ ($p < 0.0001$) → **5.3-month half-life** back to macro/tax equilibrium.
  - **Aaa Spread (`ECM3`):** $\gamma = -0.103$ ($p = 0.0003$) → **6.4-month half-life**.
  - **Total Baa YTM (`ECM4`):** $\gamma = -0.047$ ($p = 0.0076$) → **14.3-month half-life**.

---

## 5. Robustness & Structural Breaks (`robustness_summary.csv`, `structural_breaks_chow.csv`)

1. **Swapping Inflation Measures in Treasury Fisher (`M1a`):**
   - `EXPINF10YR`: `2.573` ($R^2 = 0.986$) — inflated in levels by secular $r^*$ co-movement and model use of Treasury yields.
   - `T10YIE` (10Y breakeven, 2003–2026): **`0.722`** (SE `0.451`, 95% CI `[-0.16, 1.61]`, includes `1.0`).
   - `MICH` (1Y household survey) and `CPI YoY`: near zero (`-0.16`, `-0.03`) once `fedfunds` is held constant, showing long-term yields respond to **long-horizon** anchored inflation expectations, not noisy 1-year CPI swings.
2. **Swapping Maturity Benchmark & Credit Rating for Corporate Tax Effect (`M2a`):**
   - `Baa − 10Y`: `+0.0343` ($p < 0.0001$)
   - `Baa − 30Y` (full 539 mos): `+0.0317` ($p = 0.0002$)
   - `Baa − 20Y` (1993–2026): `+0.0331` ($p = 0.0001$)
   - `Baa − 10Y` + `VIXCLS` (1990–2026): `+0.0308` ($p < 0.0001$, $R^2 = 0.856$)
   - `Aaa − 10Y`: `+0.0238` ($p = 0.0007$) | `Aaa − 30Y`: `+0.0212` ($p = 0.0014$)
   - Subsamples: Post-GFC (`2008–2026`) = `+0.0306` ($p = 0.0053$); Pre-COVID (`1982–2019`) = `+0.0308` ($p = 0.0094$); Pre-GFC (`1982–2007`) = `+0.0509` (wider SE `0.0319`, $p = 0.110$).
3. **Structural Breaks (Chow Tests):**
   - Treasury Fisher shows **no** structural break at OBRA 1993 ($F = 0.34$, $p = 0.80$) and weak evidence at TRA 1986 ($p = 0.030$), but **major breaks** at **GFC/ZLB-QE (`2008-09`, $F = 6.50$)**, **TCJA (`2018-01`, $F = 60.14$)**, and **COVID/SMCCF (`2020-03`, $F = 41.61$)**, where post-2020 `expinf10yr` slope drops from `2.66` to `2.10`.
   - Both Baa and Aaa spread models reject parameter stability ($p < 0.001$) across all five break dates—confirming that crisis regimes, QE, and tax-era shifts alter spread sensitivities over time.

---

## 6. What Doesn't Fit: Largest Residual Episodes & Caveats (`top_anomalies.csv`)

These episodes become **annotations and caveats** in Phase 5 visualizations:

1. **Late 2021 – Mid 2022 (Fed Behind the Curve / ZLB + QE Tapering):** Treasury yields ran **−0.8 to −1.1 pp *below*** the Fisher model (`2021-11` to `2022-06`) because QE and zero policy rates held 10Y yields down even as inflation expectations surged; by **June 2023**, rapid Fed hikes & QT pushed actual yields **`+1.04` pp *above*** model.
2. **Oct–Nov 2002 (Enron / WorldCom Corporate Accounting Wave):** Baa spreads traded **`+0.83` to `+1.00` pp *above*** what broad financial conditions (`NFCI`) and taxes predicted—an idiosyncratic corporate-governance shock.
3. **Mar–Apr 2009 (Global Financial Crisis Trough):** Baa spreads spiked **`+0.83` to `+1.00` pp *above*** model during peak banking solvency panic before Fed liquidity backstops took hold.
4. **Oct–Dec 2017 (TCJA Front-Running):** Baa spreads traded **`−0.59` to `−0.61` pp *below*** model in the exact quarter Congress passed the TCJA corporate tax cut—showing forward-looking bond markets priced the corporate rate reduction *before* Jan 1, 2018.
5. **1982–1984 Volcker Volatility:** Sharp swings in early 1982–1984 (e.g., May–Jun 1984 Treasury selloff pushing Aaa spreads briefly negative and Baa spreads `−0.92` pp below model; early 1983 post-recession corporate defaults pushing Baa spreads `+1.08` pp above model).
6. **Key Analytical Caveats:**
   - **Cleveland Fed `EXPINF10YR` endogeneity:** Because `EXPINF10YR` uses Treasury yields as a model input, level $R^2$ (`0.986`) overstates independent explanatory power; first-difference (`1.18`) and post-2003 `T10YIE` (`0.72`) specs provide cleaner Fisher benchmarks.
   - **Tax identification limits:** Only two large federal corporate rate cuts occurred in 44 years (TRA 1986 and TCJA 2017). While the level spread association (`+3.4` bps/pp) is striking and consistent across maturities and controls, lack of significance in 12-month differences (`p = 0.629`) warns against treating it as pure causal proof rather than a strong conditional pattern.
