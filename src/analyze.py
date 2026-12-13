"""Phase 4: Exploratory analysis, descriptive comparisons, time-series regressions,
robustness checks, structural break tests, and residual/episode diagnostics.

Usage:
    uv run python src/analyze.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from scipy import stats
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import PROCESSED_DIR, TAX_REFORMS

OUT_DIR = ROOT / "outputs" / "phase4"
EDA_DIR = OUT_DIR / "eda"


def load_data() -> pd.DataFrame:
    df = pd.read_parquet(PROCESSED_DIR / "monthly_dataset.parquet")
    df.index = pd.to_datetime(df.index)
    return df.sort_index()


# ---------------------------------------------------------------------------
# 1. Exploratory Sanity Plots (Confirm Data Looks Right)
# ---------------------------------------------------------------------------
def build_eda_plots(df: pd.DataFrame) -> list[Path]:
    """Generate 3 interactive Plotly HTML sanity-check charts for Phase 4."""
    EDA_DIR.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []

    def add_recession_shading(fig: go.Figure, row: int | None = None, col: int | None = None) -> None:
        rec = df["usrec"]
        starts = df.index[(rec == 1) & (rec.shift(1, fill_value=0) == 0)]
        ends = df.index[(rec == 1) & (rec.shift(-1, fill_value=0) == 0)]
        for s, e in zip(starts, ends):
            kwargs: dict[str, Any] = dict(
                x0=s,
                x1=e,
                fillcolor="rgba(150, 150, 150, 0.22)",
                layer="below",
                line_width=0,
            )
            if row is not None and col is not None:
                kwargs["row"] = row
                kwargs["col"] = col
            fig.add_vrect(**kwargs)

    # Chart 1: Yields Over Time
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=df.index, y=df["baa"], name="Moody's Baa YTM", line=dict(color="#c0392b", width=2)))
    fig1.add_trace(go.Scatter(x=df.index, y=df["aaa"], name="Moody's Aaa YTM", line=dict(color="#2980b9", width=2)))
    fig1.add_trace(go.Scatter(x=df.index, y=df["dgs10"], name="10Y Treasury (DGS10)", line=dict(color="#2c3e50", width=1.8)))
    fig1.add_trace(go.Scatter(x=df.index, y=df["fedfunds"], name="Fed Funds Rate", line=dict(color="#7f8c8d", width=1.2, dash="dot")))
    add_recession_shading(fig1)
    fig1.update_layout(
        title="EDA 1: US Corporate Yields, 10Y Treasury & Policy Rate (1982–2026)",
        yaxis_title="Yield (%)",
        template="plotly_white",
        hovermode="x unified",
        legend=dict(orientation="h", y=1.08),
    )
    p1 = EDA_DIR / "01_yields_over_time.html"
    fig1.write_html(p1, include_plotlyjs="cdn")
    paths.append(p1)

    # Chart 2: Spreads & Financial Conditions + Tax Reform Lines
    fig2 = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=("Corporate Credit Spreads vs. 10Y Treasury (pp)", "Chicago Fed NFCI & Statutory Federal Tax Rates"),
        specs=[[{"secondary_y": False}], [{"secondary_y": True}]],
    )
    fig2.add_trace(go.Scatter(x=df.index, y=df["spread_baa_10y"], name="Baa − 10Y Spread", line=dict(color="#c0392b", width=2)), row=1, col=1)
    fig2.add_trace(go.Scatter(x=df.index, y=df["spread_aaa_10y"], name="Aaa − 10Y Spread", line=dict(color="#2980b9", width=1.8)), row=1, col=1)
    fig2.add_trace(go.Scatter(x=df.index, y=df["baa_aaa_spread"], name="Baa − Aaa Default Spread", line=dict(color="#8e44ad", width=1.4, dash="dash")), row=1, col=1)

    fig2.add_trace(go.Scatter(x=df.index, y=df["nfci"], name="NFCI (left)", line=dict(color="#d35400", width=1.6)), row=2, col=1, secondary_y=False)
    fig2.add_trace(go.Scatter(x=df.index, y=df["corp_tax_rate"], name="Corp Tax Rate % (right)", line=dict(color="#16a085", width=2, shape="hv")), row=2, col=1, secondary_y=True)
    fig2.add_trace(go.Scatter(x=df.index, y=df["pers_top_eff_interest_rate"], name="Top Personal+NIIT % (right)", line=dict(color="#34495e", width=1.6, dash="dot", shape="hv")), row=2, col=1, secondary_y=True)

    add_recession_shading(fig2, row=1, col=1)
    add_recession_shading(fig2, row=2, col=1)
    for r in TAX_REFORMS:
        fig2.add_vline(x=pd.Timestamp(r["effective"]), line_width=1, line_dash="dash", line_color="rgba(22,160,133,0.6)")

    fig2.update_yaxes(title_text="Spread (pp)", row=1, col=1)
    fig2.update_yaxes(title_text="NFCI", row=2, col=1, secondary_y=False)
    fig2.update_yaxes(title_text="Statutory Tax Rate (%)", row=2, col=1, secondary_y=True)
    fig2.update_layout(
        title="EDA 2: Corporate Credit Spreads, Financial Stress & Federal Tax Reforms",
        template="plotly_white",
        hovermode="x unified",
        height=680,
    )
    p2 = EDA_DIR / "02_spreads_and_stress.html"
    fig2.write_html(p2, include_plotlyjs="cdn")
    paths.append(p2)

    # Chart 3: Inflation Measures & Real Yield Cross-Check
    fig3 = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.08,
        subplot_titles=("Expected vs. Realized Inflation Measures (%)", "Ex-Ante 10Y Real Yield vs. Market 10Y TIPS Yield (%)"),
    )
    fig3.add_trace(go.Scatter(x=df.index, y=df["expinf10yr"], name="Cleveland Fed 10Y Exp Inf", line=dict(color="#e67e22", width=2.2)), row=1, col=1)
    fig3.add_trace(go.Scatter(x=df.index, y=df["mich"], name="UMich 1Y Exp Inf", line=dict(color="#8e44ad", width=1.4)), row=1, col=1)
    fig3.add_trace(go.Scatter(x=df.index, y=df["t10yie"], name="10Y Breakeven (T10YIE)", line=dict(color="#16a085", width=1.6)), row=1, col=1)
    fig3.add_trace(go.Scatter(x=df.index, y=df["cpi_yoy_pct"], name="Realized CPI YoY", line=dict(color="#95a5a6", width=1.2)), row=1, col=1)

    fig3.add_trace(go.Scatter(x=df.index, y=df["real_yield_10y_exp"], name="DGS10 − EXPINF10YR", line=dict(color="#2980b9", width=2)), row=2, col=1)
    fig3.add_trace(go.Scatter(x=df.index, y=df["dfii10"], name="10Y TIPS Yield (DFII10)", line=dict(color="#27ae60", width=1.8, dash="dash")), row=2, col=1)

    add_recession_shading(fig3, row=1, col=1)
    add_recession_shading(fig3, row=2, col=1)
    fig3.update_yaxes(title_text="Inflation (%)", row=1, col=1)
    fig3.update_yaxes(title_text="Real Yield (%)", row=2, col=1)
    fig3.update_layout(
        title="EDA 3: Inflation Expectations, Realized CPI & Ex-Ante Real Yields",
        template="plotly_white",
        hovermode="x unified",
        height=660,
    )
    p3 = EDA_DIR / "03_inflation_measures.html"
    fig3.write_html(p3, include_plotlyjs="cdn")
    paths.append(p3)

    return paths


# ---------------------------------------------------------------------------
# 2. Descriptive Comparisons (Inflation Regimes & Tax Event Windows)
# ---------------------------------------------------------------------------
def compute_descriptive_tables(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    metrics = [
        "aaa",
        "baa",
        "dgs10",
        "expinf10yr",
        "cpi_yoy_pct",
        "real_yield_10y_exp",
        "spread_aaa_10y",
        "spread_baa_10y",
        "baa_aaa_spread",
        "fedfunds",
        "nfci",
    ]
    rows: list[dict[str, Any]] = []
    for scheme_col, scheme_name in [("expinf_regime", "10Y Expected Inflation"), ("cpi_regime", "Realized CPI YoY")]:
        order = ["Low (<2.5%)", "Moderate (2.5%-4.0%)", "High (>=4.0%)"]
        for regime in order:
            sub = df.loc[df[scheme_col] == regime]
            rec: dict[str, Any] = {
                "regime_scheme": scheme_name,
                "regime": regime,
                "n_months": len(sub),
                "recession_share_pct": round(sub["usrec"].mean() * 100.0, 1),
            }
            for m in metrics:
                rec[f"{m}_mean"] = round(float(sub[m].mean()), 3)
            rows.append(rec)
    regime_df = pd.DataFrame(rows)

    # Before vs. After each tax reform (±12m and ±24m around both effective & enactment dates)
    event_rows: list[dict[str, Any]] = []
    event_vars = ["dgs10", "aaa", "baa", "spread_aaa_10y", "spread_baa_10y", "baa_aaa_spread", "expinf10yr", "real_yield_10y_exp"]
    for reform in TAX_REFORMS:
        for date_type in ["effective", "enacted"]:
            ev_dt = pd.Timestamp(reform[date_type])
            for win_m in [12, 24]:
                pre_start = ev_dt - pd.DateOffset(months=win_m)
                pre_end = ev_dt - pd.DateOffset(months=1)
                post_start = ev_dt
                post_end = ev_dt + pd.DateOffset(months=win_m - 1)
                pre = df.loc[pre_start:pre_end]
                post = df.loc[post_start:post_end]
                row: dict[str, Any] = {
                    "reform": reform["label"],
                    "date_type": date_type,
                    "event_date": ev_dt.strftime("%Y-%m-%d"),
                    "window_months": win_m,
                    "n_pre": len(pre),
                    "n_post": len(post),
                    "corp_tax_pre": round(float(pre["corp_tax_rate"].mean()), 2),
                    "corp_tax_post": round(float(post["corp_tax_rate"].mean()), 2),
                    "pers_eff_pre": round(float(pre["pers_top_eff_interest_rate"].mean()), 2),
                    "pers_eff_post": round(float(post["pers_top_eff_interest_rate"].mean()), 2),
                    "usrec_pre_pct": round(float(pre["usrec"].mean() * 100), 1),
                    "usrec_post_pct": round(float(post["usrec"].mean() * 100), 1),
                }
                for v in event_vars:
                    mu_pre = float(pre[v].mean())
                    mu_post = float(post[v].mean())
                    diff = mu_post - mu_pre
                    _, pval = stats.ttest_ind(post[v].dropna(), pre[v].dropna(), equal_var=False)
                    row[f"{v}_pre"] = round(mu_pre, 3)
                    row[f"{v}_post"] = round(mu_post, 3)
                    row[f"{v}_diff"] = round(diff, 3)
                    row[f"{v}_pval"] = round(float(pval), 4)
                event_rows.append(row)
    tax_events_df = pd.DataFrame(event_rows)
    return regime_df, tax_events_df


# ---------------------------------------------------------------------------
# 3. Stationarity (ADF Unit-Root Tests)
# ---------------------------------------------------------------------------
def run_adf_tests(df: pd.DataFrame) -> pd.DataFrame:
    test_cols = [
        "aaa",
        "baa",
        "dgs10",
        "dgs30",
        "expinf10yr",
        "mich",
        "cpi_yoy_pct",
        "real_yield_10y_exp",
        "spread_aaa_10y",
        "spread_baa_10y",
        "baa_aaa_spread",
        "fedfunds",
        "nfci",
        "slope_10y_2y",
    ]
    rows: list[dict[str, Any]] = []
    for col in test_cols:
        s = df[col].dropna()
        stat_lvl, p_lvl, lags_lvl, n_lvl, *_ = adfuller(s, autolag="AIC", result_object=False)
        ds = s.diff().dropna()
        stat_diff, p_diff, lags_diff, n_diff, *_ = adfuller(ds, autolag="AIC", result_object=False)
        rows.append(
            {
                "series": col,
                "n_obs": n_lvl,
                "adf_level_stat": round(float(stat_lvl), 3),
                "adf_level_pval": round(float(p_lvl), 4),
                "level_lags": int(lags_lvl),
                "level_stationary_5pct": bool(p_lvl < 0.05),
                "adf_diff_stat": round(float(stat_diff), 3),
                "adf_diff_pval": round(float(p_diff), 4),
                "diff_lags": int(lags_diff),
                "diff_stationary_5pct": bool(p_diff < 0.05),
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 4. Regression Helper (OLS with Newey-West HAC SEs)
# ---------------------------------------------------------------------------
def fit_hac_ols(
    df: pd.DataFrame,
    y_col: str,
    x_cols: list[str],
    model_id: str,
    model_group: str,
    description: str,
    maxlags: int = 12,
    diff_periods: int | None = None,
) -> tuple[sm.regression.linear_model.RegressionResultsWrapper, pd.DataFrame, list[dict[str, Any]]]:
    cols = [y_col] + x_cols
    sub = df[cols].copy()
    if diff_periods is not None:
        sub = sub.diff(diff_periods)
    sub = sub.dropna()

    y = sub[y_col]
    X = sm.add_constant(sub[x_cols], has_constant="add")
    res = sm.OLS(y, X).fit(cov_type="HAC", cov_kwds={"maxlags": maxlags})

    ci = res.conf_int()
    coef_rows: list[dict[str, Any]] = []
    for term in res.params.index:
        coef_rows.append(
            {
                "model_id": model_id,
                "model_group": model_group,
                "description": description,
                "dependent": f"d{diff_periods}_{y_col}" if diff_periods else y_col,
                "diff_periods": diff_periods or 0,
                "term": term,
                "coef": float(res.params[term]),
                "se_hac": float(res.bse[term]),
                "t_stat": float(res.tvalues[term]),
                "p_value": float(res.pvalues[term]),
                "ci_low_95": float(ci.loc[term, 0]),
                "ci_high_95": float(ci.loc[term, 1]),
                "r2": float(res.rsquared),
                "adj_r2": float(res.rsquared_adj),
                "n_obs": int(res.nobs),
                "start_date": sub.index.min().strftime("%Y-%m-%d"),
                "end_date": sub.index.max().strftime("%Y-%m-%d"),
                "hac_lags": maxlags,
            }
        )
    return res, sub, coef_rows


def run_core_regressions(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Run all core Phase 4 models (Levels HAC, 1M Diff, 12M Diff) and collect residuals."""
    all_rows: list[dict[str, Any]] = []
    extras: dict[str, Any] = {}

    # --- Piece A: Treasury Yield on Expected Inflation (Fisher Effect) ---
    res_tsy_base, sub_tsy_base, rows = fit_hac_ols(
        df,
        y_col="dgs10",
        x_cols=["expinf10yr", "fedfunds"],
        model_id="M1a_tsy_fisher_levels",
        model_group="1_Treasury_Fisher",
        description="10Y Treasury on 10Y Expected Inflation + Fed Funds (Levels, HAC-12)",
    )
    all_rows.extend(rows)
    # Wald test: H0: beta(expinf10yr) == 1.0
    wt = res_tsy_base.wald_test("expinf10yr = 1", scalar=True)
    extras["fisher_wald_base_stat"] = float(wt.statistic)
    extras["fisher_wald_base_pval"] = float(wt.pvalue)

    res_tsy_tax, _, rows = fit_hac_ols(
        df,
        y_col="dgs10",
        x_cols=["expinf10yr", "fedfunds", "corp_tax_rate", "pers_top_eff_interest_rate", "usrec", "nfci"],
        model_id="M1b_tsy_fisher_with_taxes",
        model_group="1_Treasury_Fisher",
        description="10Y Treasury on Expected Inflation, Policy, Tax Rates & Macro Controls (Levels, HAC-12)",
    )
    all_rows.extend(rows)
    wt_tax = res_tsy_tax.wald_test("expinf10yr = 1", scalar=True)
    extras["fisher_wald_tax_stat"] = float(wt_tax.statistic)
    extras["fisher_wald_tax_pval"] = float(wt_tax.pvalue)

    # First-difference (1M) & 12-month difference Fisher models
    _, _, rows = fit_hac_ols(
        df,
        y_col="dgs10",
        x_cols=["expinf10yr", "fedfunds"],
        model_id="M1c_tsy_fisher_diff1m",
        model_group="1_Treasury_Fisher",
        description="10Y Treasury Fisher Model in 1-Month First Differences (HAC-6)",
        maxlags=6,
        diff_periods=1,
    )
    all_rows.extend(rows)

    _, _, rows = fit_hac_ols(
        df,
        y_col="dgs10",
        x_cols=["expinf10yr", "fedfunds", "corp_tax_rate", "pers_top_eff_interest_rate", "nfci"],
        model_id="M1d_tsy_fisher_diff12m",
        model_group="1_Treasury_Fisher",
        description="10Y Treasury Fisher + Tax Model in 12-Month Differences (HAC-12)",
        maxlags=12,
        diff_periods=12,
    )
    all_rows.extend(rows)

    # --- Piece B: Credit Spreads on Tax Variables + Credit/Macro Controls ---
    spread_controls = ["corp_tax_rate", "pers_top_eff_interest_rate", "expinf10yr", "usrec", "nfci", "slope_10y_2y"]

    res_baa_sp, sub_baa_sp, rows = fit_hac_ols(
        df,
        y_col="spread_baa_10y",
        x_cols=spread_controls,
        model_id="M2a_spread_baa_levels",
        model_group="2_Credit_Spreads",
        description="Baa − 10Y Credit Spread on Tax Rates, Expected Inflation & Macro/Credit Controls (HAC-12)",
    )
    all_rows.extend(rows)

    res_aaa_sp, sub_aaa_sp, rows = fit_hac_ols(
        df,
        y_col="spread_aaa_10y",
        x_cols=spread_controls,
        model_id="M2b_spread_aaa_levels",
        model_group="2_Credit_Spreads",
        description="Aaa − 10Y Credit Spread on Tax Rates, Expected Inflation & Macro/Credit Controls (HAC-12)",
    )
    all_rows.extend(rows)

    # Separate default-tier spread (Baa - Aaa) model
    _, _, rows = fit_hac_ols(
        df,
        y_col="baa_aaa_spread",
        x_cols=spread_controls,
        model_id="M2c_spread_baa_aaa_levels",
        model_group="2_Credit_Spreads",
        description="Baa − Aaa Default Spread on Tax Rates, Expected Inflation & Macro/Credit Controls (HAC-12)",
    )
    all_rows.extend(rows)

    # Reform step-dummy specification (Effective dates vs. Enactment dates)
    eff_dummies = ["post_tra1986", "post_obra1993", "post_jgtrra2003", "post_atra2013", "post_tcja2017"]
    enacted_dummies = ["enacted_tra1986", "enacted_obra1993", "enacted_jgtrra2003", "enacted_atra2013", "enacted_tcja2017"]

    _, _, rows = fit_hac_ols(
        df,
        y_col="spread_baa_10y",
        x_cols=eff_dummies + ["expinf10yr", "usrec", "nfci", "slope_10y_2y"],
        model_id="M2d_spread_baa_eff_dummies",
        model_group="2_Credit_Spreads",
        description="Baa Spread with Effective-Date Tax Reform Step Dummies (HAC-12)",
    )
    all_rows.extend(rows)

    _, _, rows = fit_hac_ols(
        df,
        y_col="spread_baa_10y",
        x_cols=enacted_dummies + ["expinf10yr", "usrec", "nfci", "slope_10y_2y"],
        model_id="M2e_spread_baa_enacted_dummies",
        model_group="2_Credit_Spreads",
        description="Baa Spread with Enactment-Date Tax Reform Step Dummies (HAC-12)",
    )
    all_rows.extend(rows)

    # First-difference (1M) & 12M difference spread models
    _, _, rows = fit_hac_ols(
        df,
        y_col="spread_baa_10y",
        x_cols=spread_controls,
        model_id="M2f_spread_baa_diff1m",
        model_group="2_Credit_Spreads",
        description="Baa Spread in 1-Month First Differences (HAC-6)",
        maxlags=6,
        diff_periods=1,
    )
    all_rows.extend(rows)

    _, _, rows = fit_hac_ols(
        df,
        y_col="spread_baa_10y",
        x_cols=spread_controls,
        model_id="M2g_spread_baa_diff12m",
        model_group="2_Credit_Spreads",
        description="Baa Spread in 12-Month Differences (HAC-12)",
        maxlags=12,
        diff_periods=12,
    )
    all_rows.extend(rows)

    # --- Piece C: Total Corporate YTM on Everything Together ---
    # C1: Reduced-form YTM (without DGS10 on RHS, so inflation & policy flow through total YTM)
    reduced_x = ["expinf10yr", "fedfunds", "corp_tax_rate", "pers_top_eff_interest_rate", "usrec", "nfci"]
    res_baa_rf, sub_baa_rf, rows = fit_hac_ols(
        df,
        y_col="baa",
        x_cols=reduced_x,
        model_id="M3a_ytm_baa_reduced_levels",
        model_group="3_Total_Corporate_YTM",
        description="Total Baa YTM on Expected Inflation, Policy, Tax Rates & Credit Controls (Levels, HAC-12)",
    )
    all_rows.extend(rows)

    _, _, rows = fit_hac_ols(
        df,
        y_col="aaa",
        x_cols=reduced_x,
        model_id="M3b_ytm_aaa_reduced_levels",
        model_group="3_Total_Corporate_YTM",
        description="Total Aaa YTM on Expected Inflation, Policy, Tax Rates & Credit Controls (Levels, HAC-12)",
    )
    all_rows.extend(rows)

    # C2: Conditional on risk-free benchmark (DGS10 on RHS — direct test of core question!)
    cond_x = ["dgs10", "expinf10yr", "corp_tax_rate", "pers_top_eff_interest_rate", "usrec", "nfci", "slope_10y_2y"]
    res_baa_cond, sub_baa_cond, rows = fit_hac_ols(
        df,
        y_col="baa",
        x_cols=cond_x,
        model_id="M3c_ytm_baa_conditional_levels",
        model_group="3_Total_Corporate_YTM",
        description="Total Baa YTM Conditional on 10Y Risk-Free Rate, Inflation, Taxes & Credit Controls (HAC-12)",
    )
    all_rows.extend(rows)

    _, _, rows = fit_hac_ols(
        df,
        y_col="aaa",
        x_cols=cond_x,
        model_id="M3d_ytm_aaa_conditional_levels",
        model_group="3_Total_Corporate_YTM",
        description="Total Aaa YTM Conditional on 10Y Risk-Free Rate, Inflation, Taxes & Credit Controls (HAC-12)",
    )
    all_rows.extend(rows)

    # C3: 1M and 12M difference total YTM models
    _, _, rows = fit_hac_ols(
        df,
        y_col="baa",
        x_cols=cond_x,
        model_id="M3e_ytm_baa_conditional_diff1m",
        model_group="3_Total_Corporate_YTM",
        description="Total Baa YTM Conditional Model in 1-Month First Differences (HAC-6)",
        maxlags=6,
        diff_periods=1,
    )
    all_rows.extend(rows)

    _, _, rows = fit_hac_ols(
        df,
        y_col="baa",
        x_cols=reduced_x,
        model_id="M3f_ytm_baa_reduced_diff12m",
        model_group="3_Total_Corporate_YTM",
        description="Total Baa YTM Reduced-Form Model in 12-Month Differences (HAC-12)",
        maxlags=12,
        diff_periods=12,
    )
    all_rows.extend(rows)

    # Collect fitted values and residuals for episode / anomaly analysis
    resid_df = pd.DataFrame(index=df.index)
    resid_df["dgs10_actual"] = df["dgs10"]
    resid_df["dgs10_fitted"] = res_tsy_base.fittedvalues.reindex(df.index)
    resid_df["dgs10_resid"] = res_tsy_base.resid.reindex(df.index)

    resid_df["spread_baa_actual"] = df["spread_baa_10y"]
    resid_df["spread_baa_fitted"] = res_baa_sp.fittedvalues.reindex(df.index)
    resid_df["spread_baa_resid"] = res_baa_sp.resid.reindex(df.index)

    resid_df["spread_aaa_actual"] = df["spread_aaa_10y"]
    resid_df["spread_aaa_fitted"] = res_aaa_sp.fittedvalues.reindex(df.index)
    resid_df["spread_aaa_resid"] = res_aaa_sp.resid.reindex(df.index)

    resid_df["baa_rf_actual"] = df["baa"]
    resid_df["baa_rf_fitted"] = res_baa_rf.fittedvalues.reindex(df.index)
    resid_df["baa_rf_resid"] = res_baa_rf.resid.reindex(df.index)

    resid_df["baa_cond_fitted"] = res_baa_cond.fittedvalues.reindex(df.index)
    resid_df["baa_cond_resid"] = res_baa_cond.resid.reindex(df.index)
    resid_df["era"] = df["era"]
    resid_df["usrec"] = df["usrec"]

    # Incremental R² / Variance Decomposition for Reduced-Form Baa YTM & Aaa YTM
    def incremental_r2(target: str) -> dict[str, float]:
        r_inf = sm.OLS(df[target], sm.add_constant(df[["expinf10yr"]])).fit().rsquared
        r_inf_rf = sm.OLS(df[target], sm.add_constant(df[["expinf10yr", "real_yield_10y_exp"]])).fit().rsquared
        r_plus_credit = sm.OLS(df[target], sm.add_constant(df[["expinf10yr", "real_yield_10y_exp", "usrec", "nfci", "slope_10y_2y"]])).fit().rsquared
        r_full = sm.OLS(
            df[target],
            sm.add_constant(df[["expinf10yr", "real_yield_10y_exp", "usrec", "nfci", "slope_10y_2y", "corp_tax_rate", "pers_top_eff_interest_rate"]]),
        ).fit().rsquared
        return {
            "r2_expinf_only": round(float(r_inf), 4),
            "r2_plus_real_rate": round(float(r_inf_rf), 4),
            "r2_plus_credit_macro": round(float(r_plus_credit), 4),
            "r2_plus_taxes_full": round(float(r_full), 4),
            "delta_r2_taxes": round(float(r_full - r_plus_credit), 4),
        }

    extras["incremental_r2_baa"] = incremental_r2("baa")
    extras["incremental_r2_aaa"] = incremental_r2("aaa")

    # Also compute exact identity variance share decomposition of Baa & Aaa YTM:
    # Var(Y) = Cov(Y, Real) + Cov(Y, ExpInf) + Cov(Y, Spread)  => shares sum exactly to 100%!
    for rating, sp_col in [("baa", "spread_baa_10y"), ("aaa", "spread_aaa_10y")]:
        var_y = float(df[rating].var())
        cov_real = float(df[rating].cov(df["real_yield_10y_exp"]))
        cov_inf = float(df[rating].cov(df["expinf10yr"]))
        cov_sp = float(df[rating].cov(df[sp_col]))
        extras[f"var_decomp_{rating}"] = {
            "total_var": round(var_y, 4),
            "real_yield_share_pct": round(cov_real / var_y * 100.0, 2),
            "expinf_share_pct": round(cov_inf / var_y * 100.0, 2),
            "spread_share_pct": round(cov_sp / var_y * 100.0, 2),
        }

    return pd.DataFrame(all_rows), resid_df, extras


# ---------------------------------------------------------------------------
# 5. Engle-Granger Cointegration & Error-Correction Models (ECM)
# ---------------------------------------------------------------------------
def run_ecm_models(df: pd.DataFrame) -> pd.DataFrame:
    specs = [
        (
            "ECM1_Treasury_Fisher",
            "dgs10",
            ["expinf10yr", "fedfunds"],
        ),
        (
            "ECM2_Baa_Spread",
            "spread_baa_10y",
            ["corp_tax_rate", "pers_top_eff_interest_rate", "expinf10yr", "usrec", "nfci", "slope_10y_2y"],
        ),
        (
            "ECM3_Aaa_Spread",
            "spread_aaa_10y",
            ["corp_tax_rate", "pers_top_eff_interest_rate", "expinf10yr", "usrec", "nfci", "slope_10y_2y"],
        ),
        (
            "ECM4_Baa_YTM_Reduced",
            "baa",
            ["expinf10yr", "fedfunds", "corp_tax_rate", "pers_top_eff_interest_rate", "usrec", "nfci"],
        ),
    ]
    rows: list[dict[str, Any]] = []
    for name, y_col, x_cols in specs:
        sub = df[[y_col] + x_cols].dropna().copy()
        # Step 1: Long-run levels regression
        lr_res = sm.OLS(sub[y_col], sm.add_constant(sub[x_cols])).fit(cov_type="HAC", cov_kwds={"maxlags": 12})
        ect = lr_res.resid
        adf_stat, adf_p, adf_lags, *_ = adfuller(ect, autolag="AIC", result_object=False)

        # Step 2: Error-correction model in monthly first differences
        dsub = sub.diff()
        dsub["ect_lag1"] = ect.shift(1)
        dsub = dsub.dropna()

        ecm_X = sm.add_constant(dsub[["ect_lag1"] + x_cols])
        ecm_res = sm.OLS(dsub[y_col], ecm_X).fit(cov_type="HAC", cov_kwds={"maxlags": 6})
        gamma = float(ecm_res.params["ect_lag1"])
        half_life_months = float(-np.log(2) / np.log(1 + gamma)) if (-1 < gamma < 0) else np.nan

        rows.append(
            {
                "ecm_model": name,
                "dependent": y_col,
                "n_obs": int(ecm_res.nobs),
                "lr_r2": round(float(lr_res.rsquared), 4),
                "resid_adf_stat": round(float(adf_stat), 3),
                "resid_adf_pval": round(float(adf_p), 4),
                "resid_adf_lags": int(adf_lags),
                "ecm_speed_gamma": round(gamma, 4),
                "ecm_gamma_se_hac": round(float(ecm_res.bse["ect_lag1"]), 4),
                "ecm_gamma_pval": round(float(ecm_res.pvalues["ect_lag1"]), 4),
                "half_life_months": round(half_life_months, 1) if not np.isnan(half_life_months) else np.nan,
                "ecm_r2": round(float(ecm_res.rsquared), 4),
                "sr_expinf_coef": round(float(ecm_res.params.get("expinf10yr", np.nan)), 4),
                "sr_expinf_pval": round(float(ecm_res.pvalues.get("expinf10yr", np.nan)), 4),
                "lr_expinf_coef": round(float(lr_res.params.get("expinf10yr", np.nan)), 4),
                "lr_corp_tax_coef": round(float(lr_res.params.get("corp_tax_rate", np.nan)), 4) if "corp_tax_rate" in lr_res.params else np.nan,
                "lr_corp_tax_pval": round(float(lr_res.pvalues.get("corp_tax_rate", np.nan)), 4) if "corp_tax_rate" in lr_res.params else np.nan,
                "lr_pers_tax_coef": round(float(lr_res.params.get("pers_top_eff_interest_rate", np.nan)), 4) if "pers_top_eff_interest_rate" in lr_res.params else np.nan,
                "lr_pers_tax_pval": round(float(lr_res.pvalues.get("pers_top_eff_interest_rate", np.nan)), 4) if "pers_top_eff_interest_rate" in lr_res.params else np.nan,
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 6. Robustness Grid & Structural Break (Chow) Tests
# ---------------------------------------------------------------------------
def run_robustness_checks(df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []

    def record_check(
        check_group: str,
        check_name: str,
        sub_df: pd.DataFrame,
        y_col: str,
        x_cols: list[str],
        focus_var: str,
        maxlags: int = 12,
    ) -> None:
        res, used, _ = fit_hac_ols(sub_df, y_col, x_cols, check_name, check_group, check_name, maxlags=maxlags)
        ci = res.conf_int()
        rows.append(
            {
                "check_group": check_group,
                "check_name": check_name,
                "dependent": y_col,
                "focus_var": focus_var,
                "coef": round(float(res.params[focus_var]), 4),
                "se_hac": round(float(res.bse[focus_var]), 4),
                "p_value": round(float(res.pvalues[focus_var]), 4),
                "ci_low_95": round(float(ci.loc[focus_var, 0]), 4),
                "ci_high_95": round(float(ci.loc[focus_var, 1]), 4),
                "r2": round(float(res.rsquared), 4),
                "n_obs": int(res.nobs),
                "window": f"{used.index.min().strftime('%Y-%m')}..{used.index.max().strftime('%Y-%m')}",
            }
        )

    # A. Swap inflation measure in Treasury Fisher model
    for inf_col, label in [
        ("expinf10yr", "Primary: Cleveland Fed 10Y (EXPINF10YR)"),
        ("mich", "Swap: UMich 1Y Survey (MICH)"),
        ("cpi_yoy_pct", "Swap: Realized CPI YoY"),
        ("t10yie", "Swap: 10Y Breakeven (T10YIE, 2003+)"),
    ]:
        record_check("Inflation_Swap_Treasury", label, df, "dgs10", [inf_col, "fedfunds"], inf_col)

    # B. Swap time window in Treasury Fisher model
    for label, slc in [
        ("Full Sample (1982-2026)", df),
        ("Pre-GFC (1982-2007)", df.loc["1982-01":"2007-12"]),
        ("Post-GFC (2008-2026)", df.loc["2008-01":"2026-11"]),
        ("Pre-COVID (1982-2019)", df.loc["1982-01":"2019-12"]),
    ]:
        record_check("Window_Split_Treasury", label, slc, "dgs10", ["expinf10yr", "fedfunds"], "expinf10yr")

    # C. Swap maturity benchmark & rating in Credit Spread model (focus: corp_tax_rate)
    base_x = ["corp_tax_rate", "pers_top_eff_interest_rate", "expinf10yr", "usrec", "nfci", "slope_10y_2y"]
    for y_col, sub_df, label in [
        ("spread_baa_10y", df, "Primary: Baa − 10Y (Full 1982-2026)"),
        ("spread_baa_30y", df, "Long-End: Baa − 30Y (Full 1982-2026)"),
        ("spread_baa_20y", df.loc["1993-10":], "Long-End: Baa − 20Y (1993-10+)"),
        ("spread_aaa_10y", df, "High-Grade: Aaa − 10Y (Full 1982-2026)"),
        ("spread_aaa_30y", df, "High-Grade Long-End: Aaa − 30Y (Full 1982-2026)"),
        ("baa_aaa_spread", df, "Default Tier: Baa − Aaa (Full 1982-2026)"),
    ]:
        record_check("Maturity_Rating_Swap_CorpTax", label, sub_df, y_col, base_x, "corp_tax_rate")
        record_check("Maturity_Rating_Swap_PersTax", label, sub_df, y_col, base_x, "pers_top_eff_interest_rate")

    # D. Add VIX control (1990-present) & Pre-COVID / Post-1990 windows for Baa spread
    record_check(
        "Controls_And_Windows_Spread",
        "Add VIXCLS control (1990-2026)",
        df.loc["1990-01":],
        "spread_baa_10y",
        base_x + ["vixcls"],
        "corp_tax_rate",
    )
    record_check(
        "Controls_And_Windows_Spread",
        "Use statutory pers_top_rate (excl. NIIT)",
        df,
        "spread_baa_10y",
        ["corp_tax_rate", "pers_top_rate", "expinf10yr", "usrec", "nfci", "slope_10y_2y"],
        "pers_top_rate",
    )
    record_check(
        "Controls_And_Windows_Spread",
        "Pre-GFC window (1982-2007)",
        df.loc["1982-01":"2007-12"],
        "spread_baa_10y",
        base_x,
        "corp_tax_rate",
    )
    record_check(
        "Controls_And_Windows_Spread",
        "Post-GFC window (2008-2026)",
        df.loc["2008-01":"2026-11"],
        "spread_baa_10y",
        base_x,
        "corp_tax_rate",
    )
    record_check(
        "Controls_And_Windows_Spread",
        "Pre-COVID window (1982-2019)",
        df.loc["1982-01":"2019-12"],
        "spread_baa_10y",
        base_x,
        "corp_tax_rate",
    )

    return pd.DataFrame(rows)


def run_chow_tests(df: pd.DataFrame) -> pd.DataFrame:
    """Test parameter stability across major historical breaks using Chow F-tests."""
    breaks = [
        ("1987-01-01", "TRA 1986 Effective"),
        ("1993-01-01", "OBRA 1993 Effective"),
        ("2008-09-01", "GFC / Lehman & ZLB-QE Era"),
        ("2018-01-01", "TCJA 2017 Effective"),
        ("2020-03-01", "COVID Shock & Fed SMCCF"),
    ]
    models = [
        ("Treasury_Fisher", "dgs10", ["expinf10yr", "fedfunds"]),
        ("Baa_Spread", "spread_baa_10y", ["expinf10yr", "usrec", "nfci", "slope_10y_2y"]),
        ("Aaa_Spread", "spread_aaa_10y", ["expinf10yr", "usrec", "nfci", "slope_10y_2y"]),
    ]

    rows: list[dict[str, Any]] = []
    for m_name, y_col, x_cols in models:
        sub = df[[y_col] + x_cols].dropna()
        X_full = sm.add_constant(sub[x_cols])
        res_full = sm.OLS(sub[y_col], X_full).fit()
        rss_p = float(res_full.ssr)
        k = X_full.shape[1]

        for b_date, b_label in breaks:
            dt = pd.Timestamp(b_date)
            s1 = sub.loc[sub.index < dt]
            s2 = sub.loc[sub.index >= dt]
            if len(s1) <= k + 5 or len(s2) <= k + 5:
                continue
            r1 = sm.OLS(s1[y_col], sm.add_constant(s1[x_cols])).fit()
            r2 = sm.OLS(s2[y_col], sm.add_constant(s2[x_cols])).fit()
            rss_u = float(r1.ssr + r2.ssr)
            df1 = k
            df2 = len(sub) - 2 * k
            f_stat = ((rss_p - rss_u) / df1) / (rss_u / df2)
            p_val = float(1.0 - stats.f.cdf(f_stat, df1, df2))
            rows.append(
                {
                    "model": m_name,
                    "break_date": b_date,
                    "event_label": b_label,
                    "n_pre": len(s1),
                    "n_post": len(s2),
                    "chow_f_stat": round(float(f_stat), 2),
                    "p_value": round(p_val, 6),
                    "significant_1pct": bool(p_val < 0.01),
                    "pre_expinf_coef": round(float(r1.params["expinf10yr"]), 3),
                    "post_expinf_coef": round(float(r2.params["expinf10yr"]), 3),
                }
            )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 7. Episode & Residual Diagnostics ("What Doesn't Fit")
# ---------------------------------------------------------------------------
def identify_anomalies(resid_df: pd.DataFrame) -> pd.DataFrame:
    """Tag largest positive & negative model residuals with historical episode context."""
    def label_episode(dt: pd.Timestamp) -> str:
        ym = dt.strftime("%Y-%m")
        if "1982-01" <= ym <= "1982-12":
            return "1982 Volcker Recession & Peak Real Rates"
        if "1983-01" <= ym <= "1983-06":
            return "Early 1983 Post-Recession Corporate Distress"
        if "1984-01" <= ym <= "1984-12":
            return "1984 Treasury Spike & Continental Illinois"
        if "1987-09" <= ym <= "1988-03":
            return "Oct 1987 Crash & Flight-to-Quality"
        if "1994-01" <= ym <= "1995-03":
            return "1994 Bond Massacre (Rapid Fed Hikes)"
        if "1998-08" <= ym <= "1999-03":
            return "1998 Russian Default / LTCM Crisis"
        if "2000-01" <= ym <= "2000-12":
            return "2000 Treasury Buybacks & Dot-Com Peak"
        if "2001-09" <= ym <= "2003-03":
            return "2001–2002 Corporate Accounting Wave (Enron/WorldCom)"
        if "2003-06" <= ym <= "2004-06":
            return "2003–2004 Post-Deflation-Scare Bond Repricing"
        if "2008-09" <= ym <= "2009-09":
            return "2008–2009 Global Financial Crisis (Lehman)"
        if "2009-10" <= ym <= "2011-03":
            return "2009–2010 Post-GFC Recovery & QE2 Steepening"
        if "2011-08" <= ym <= "2013-04":
            return "2011–2012 Euro Crisis & Fed Operation Twist/QE3"
        if "2015-08" <= ym <= "2016-06":
            return "2015–2016 Oil/Energy High-Yield & China Deval Stress"
        if "2017-09" <= ym <= "2017-12":
            return "Late 2017 TCJA Tax-Cut Anticipation Rally"
        if "2020-03" <= ym <= "2021-12":
            return "2020–2021 COVID Shock, ZLB & Fed SMCCF Corporate Buying"
        if "2022-01" <= ym <= "2022-02":
            return "Early 2022 Pre-Liftoff Inflation Surge"
        if "2022-03" <= ym <= "2023-12":
            return "2022–2023 Rapid Fed Tightening & QT Cycle"
        return "Other Regime Shift"

    out_rows: list[dict[str, Any]] = []
    for col, label in [
        ("dgs10_resid", "Treasury Fisher Model (DGS10)"),
        ("spread_baa_resid", "Baa Credit Spread Model"),
    ]:
        s = resid_df[col].dropna()
        top_pos = s.nlargest(8)
        top_neg = s.nsmallest(8)
        for direction, series in [("Largest Positive (Actual > Model)", top_pos), ("Largest Negative (Actual < Model)", top_neg)]:
            for dt, val in series.items():
                out_rows.append(
                    {
                        "model": label,
                        "direction": direction,
                        "date": dt.strftime("%Y-%m"),
                        "residual_pp": round(float(val), 3),
                        "era": resid_df.loc[dt, "era"],
                        "recession": int(resid_df.loc[dt, "usrec"]),
                        "historical_context": label_episode(dt),
                    }
                )
    return pd.DataFrame(out_rows)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df = load_data()

    print("1. Generating Phase 4 EDA plots...")
    eda_paths = build_eda_plots(df)
    for p in eda_paths:
        print(f"   - {p}")

    print("2. Computing descriptive inflation-regime and tax-event tables...")
    regime_df, tax_events_df = compute_descriptive_tables(df)
    regime_df.to_csv(OUT_DIR / "descriptive_inflation_regimes.csv", index=False)
    tax_events_df.to_csv(OUT_DIR / "descriptive_tax_events.csv", index=False)

    print("3. Running ADF stationarity tests...")
    adf_df = run_adf_tests(df)
    adf_df.to_csv(OUT_DIR / "stationarity_adf_tests.csv", index=False)

    print("4. Estimating HAC level, 1M-diff, and 12M-diff regressions...")
    coef_df, resid_df, extras = run_core_regressions(df)
    coef_df.to_csv(OUT_DIR / "regression_coefficients.csv", index=False)
    resid_df.to_csv(OUT_DIR / "model_residuals_monthly.csv", float_format="%.6f")

    print("5. Running Engle-Granger cointegration & ECM models...")
    ecm_df = run_ecm_models(df)
    ecm_df.to_csv(OUT_DIR / "ecm_and_cointegration.csv", index=False)

    print("6. Running robustness grid & Chow structural break tests...")
    rob_df = run_robustness_checks(df)
    rob_df.to_csv(OUT_DIR / "robustness_summary.csv", index=False)
    chow_df = run_chow_tests(df)
    chow_df.to_csv(OUT_DIR / "structural_breaks_chow.csv", index=False)

    print("7. Tagging largest residual episodes...")
    anom_df = identify_anomalies(resid_df)
    anom_df.to_csv(OUT_DIR / "top_anomalies.csv", index=False)

    # Save extras summary JSON
    (OUT_DIR / "summary_metrics.json").write_text(json.dumps(extras, indent=2), encoding="utf-8")

    print("\nPhase 4 computation complete! Summary highlights:")
    print(f"  - Fisher Wald H0 (beta_expinf = 1) base: stat={extras['fisher_wald_base_stat']:.3f}, p={extras['fisher_wald_base_pval']:.4f}")
    print(f"  - Fisher Wald H0 (beta_expinf = 1) w/tax: stat={extras['fisher_wald_tax_stat']:.3f}, p={extras['fisher_wald_tax_pval']:.4f}")
    print(f"  - Variance shares Baa YTM: {extras['var_decomp_baa']}")
    print(f"  - Variance shares Aaa YTM: {extras['var_decomp_aaa']}")
    print(f"  - Incremental R2 Baa: {extras['incremental_r2_baa']}")
    print(f"  - Incremental R2 Aaa: {extras['incremental_r2_aaa']}")


if __name__ == "__main__":
    main()
