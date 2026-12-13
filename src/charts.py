"""Phase 5: Polished, publication-grade Plotly charts for the US Corporate Bond YTM study.

Exports reusable figure builders consumed by both the standalone HTML report generator
(`src/export_report.py`) and the interactive Streamlit dashboard (`app.py`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from src.config import PROCESSED_DIR, TAX_REFORMS

ROOT = Path(__file__).resolve().parent.parent
PHASE4_DIR = ROOT / "outputs" / "phase4"

# Cohesive, colorblind-conscious editorial palette
PALETTE = {
    "navy": "#1B365D",
    "slate": "#4A607A",
    "teal": "#0D8A7E",
    "amber": "#D97706",
    "crimson": "#B91C1C",
    "purple": "#6D28D9",
    "muted": "#64748B",
    "light_grid": "#E2E8F0",
    "recession": "rgba(148, 163, 184, 0.22)",
    "bg": "#FFFFFF",
}

ERA_COLORS = {
    "1982-1989 Volcker Disinflation": "#B91C1C",
    "1990-2000 Great Moderation": "#D97706",
    "2001-2007 Pre-GFC Cycle": "#0D8A7E",
    "2008-2019 GFC & ZLB/QE": "#2563EB",
    "2020-2023 COVID & Inflation Surge": "#7C3AED",
    "2024-Present Normalization": "#0F172A",
}

REGIME_COLORS = {
    "High (>=4.0%)": "#B91C1C",
    "Moderate (2.5%-4.0%)": "#D97706",
    "Low (<2.5%)": "#1D4ED8",
}

BASE_FONT = dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color="#0F172A")


def load_all_inputs() -> dict[str, pd.DataFrame]:
    """Load Phase 3 processed datasets and Phase 4 econometric outputs."""
    df = pd.read_parquet(PROCESSED_DIR / "monthly_dataset.parquet")
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()

    curve = pd.read_csv(PROCESSED_DIR / "yield_curve_monthly.csv", parse_dates=["date"]).set_index("date").sort_index()
    coefs = pd.read_csv(PHASE4_DIR / "regression_coefficients.csv")
    rob = pd.read_csv(PHASE4_DIR / "robustness_summary.csv")
    ecm = pd.read_csv(PHASE4_DIR / "ecm_and_cointegration.csv")
    tax_ev = pd.read_csv(PHASE4_DIR / "descriptive_tax_events.csv")
    regimes = pd.read_csv(PHASE4_DIR / "descriptive_inflation_regimes.csv")
    anomalies = pd.read_csv(PHASE4_DIR / "top_anomalies.csv")
    return {
        "df": df,
        "curve": curve,
        "coefs": coefs,
        "rob": rob,
        "ecm": ecm,
        "tax_ev": tax_ev,
        "regimes": regimes,
        "anomalies": anomalies,
    }


def _add_recession_bands(
    fig: go.Figure,
    df: pd.DataFrame,
    row: int | None = None,
    col: int | None = None,
) -> None:
    rec = df["usrec"]
    starts = df.index[(rec == 1) & (rec.shift(1, fill_value=0) == 0)]
    ends = df.index[(rec == 1) & (rec.shift(-1, fill_value=0) == 0)]
    for s, e in zip(starts, ends):
        kwargs: dict[str, Any] = dict(
            x0=s,
            x1=e,
            fillcolor=PALETTE["recession"],
            layer="below",
            line_width=0,
        )
        if row is not None and col is not None:
            kwargs["row"] = row
            kwargs["col"] = col
        fig.add_vrect(**kwargs)


def _apply_polish(fig: go.Figure, title: str, subtitle: str, height: int = 540) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        title=dict(
            text=f"<b style='color:#0F172A'>{title}</b><br><span style='font-size:12.5px;color:#334155'>{subtitle}</span>",
            font=dict(size=17, color="#0F172A"),
            x=0.01,
            xanchor="left",
            y=0.97,
            yanchor="top",
        ),
        font=BASE_FONT,
        paper_bgcolor=PALETTE["bg"],
        plot_bgcolor=PALETTE["bg"],
        height=height,
        margin=dict(l=64, r=32, t=114, b=62),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#94A3B8", font=dict(color="#0F172A", size=12)),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="right",
            x=1.0,
            bgcolor="rgba(255,255,255,0.92)",
            font=dict(color="#0F172A", size=11.5),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor="#94A3B8",
        ticks="outside",
        tickfont=dict(color="#1E293B", size=11.5),
        title_font=dict(color="#0F172A", size=12.5),
    )
    fig.update_yaxes(
        gridcolor=PALETTE["light_grid"],
        zerolinecolor="#64748B",
        zerolinewidth=1,
        tickfont=dict(color="#1E293B", size=11.5),
        title_font=dict(color="#0F172A", size=12.5),
    )
    # Ensure subplot titles and unstyled annotations keep crisp dark contrast on white canvas
    for ann in fig.layout.annotations:
        if ann.font is None or ann.font.color is None:
            ann.update(font=dict(color="#0F172A", size=13))
    return fig


# ---------------------------------------------------------------------------
# Chart 1: YTM Decomposed into Real Yield, Expected Inflation & Credit Spread
# ---------------------------------------------------------------------------
def fig_ytm_decomposition(df: pd.DataFrame, rating: str = "baa") -> go.Figure:
    """Exact additive decomposition of Corporate YTM (handles negative real yields cleanly)."""
    rating = rating.lower()
    spread_col = f"spread_{rating}_10y"
    label = "Moody's Baa" if rating == "baa" else "Moody's Aaa"

    fig = go.Figure()

    # Relative stacked bars with zero gap create a seamless area that accurately renders
    # negative real yields (2020-2021) below zero while preserving the exact additive sum.
    fig.add_trace(
        go.Bar(
            x=df.index,
            y=df["real_yield_10y_exp"],
            name="Ex-Ante 10Y Real Yield (DGS10 − ExpInf)",
            marker=dict(color="rgba(27, 54, 93, 0.78)", line=dict(width=0)),
            hovertemplate="Ex-Ante Real Yield: %{y:.2f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=df.index,
            y=df["expinf10yr"],
            name="10Y Expected Inflation (Cleveland Fed)",
            marker=dict(color="rgba(217, 119, 6, 0.80)", line=dict(width=0)),
            hovertemplate="10Y Exp Inflation: %{y:.2f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=df.index,
            y=df[spread_col],
            name=f"{label} Credit Spread (vs. 10Y Tsy)",
            marker=dict(color="rgba(185, 28, 28, 0.78)", line=dict(width=0)),
            hovertemplate="Credit Spread: %{y:.2f} pp<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df[rating],
            name=f"Total {label} YTM",
            mode="lines",
            line=dict(color="#0F172A", width=2.2),
            hovertemplate=f"<b>Total {label} YTM: %{{y:.2f}}%</b><extra></extra>",
        )
    )

    _add_recession_bands(fig, df)

    # Key historical annotations (clipped safely to date range)
    events = [
        ("1982-06-01", "Volcker Peak<br>Real Rates", 0, -40),
        ("2008-11-01", "2008–09 GFC<br>Spread Spike", 0, -45),
        ("2020-07-01", "COVID ZLB &<br>Negative Real Yields", 0, -45),
        ("2023-10-01", "Post-Inflation<br>Rate Reset", -25, -45),
    ]
    for dt_str, text, ax, ay in events:
        dt = pd.Timestamp(dt_str)
        if df.index.min() <= dt <= df.index.max():
            y_val = float(df.loc[dt, rating])
            fig.add_annotation(
                x=dt,
                y=y_val,
                text=text,
                showarrow=True,
                arrowhead=2,
                arrowsize=0.8,
                arrowcolor="#334155",
                ax=ax,
                ay=ay,
                font=dict(size=10.5, color="#0F172A"),
                bgcolor="rgba(255,255,255,0.88)",
                bordercolor="#CBD5E1",
                borderwidth=1,
            )

    fig.update_layout(barmode="relative", bargap=0.0, bargroupgap=0.0)
    fig.update_yaxes(title_text="Yield / Component (%)")
    fig.update_xaxes(title_text="")

    share_txt = (
        "Baa variance shares: 65.0% Real Yield, 35.7% Exp. Inflation, −0.7% Spread"
        if rating == "baa"
        else "Aaa variance shares: 70.5% Real Yield, 38.7% Exp. Inflation, −9.2% Spread"
    )
    return _apply_polish(
        fig,
        title=f"1. {label} Corporate YTM Decomposed Over Time (1982–2026)",
        subtitle=f"Exact additive breakdown: Real Yield + Expected Inflation + Credit Spread | {share_txt} | Gray bands = NBER recessions",
        height=540,
    )


# ---------------------------------------------------------------------------
# Chart 2: Expected Inflation vs. Corporate YTM, Colored by Era
# ---------------------------------------------------------------------------
def fig_inflation_vs_ytm(df: pd.DataFrame, rating: str = "baa") -> go.Figure:
    """Scatter of 10Y Expected Inflation vs. Corporate YTM colored by macroeconomic era."""
    rating = rating.lower()
    label = "Moody's Baa" if rating == "baa" else "Moody's Aaa"

    fig = go.Figure()
    for era, color in ERA_COLORS.items():
        sub = df.loc[df["era"] == era]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=sub["expinf10yr"],
                y=sub[rating],
                mode="markers",
                name=era,
                marker=dict(color=color, size=7, opacity=0.78, line=dict(width=0.5, color="#FFFFFF")),
                customdata=np.stack(
                    [sub.index.strftime("%Y-%m"), sub["real_yield_10y_exp"], sub[f"spread_{rating}_10y"]],
                    axis=-1,
                ),
                hovertemplate=(
                    "<b>%{customdata[0]}</b><br>"
                    "10Y Exp Inflation: %{x:.2f}%<br>"
                    f"{label} YTM: %{{y:.2f}}%<br>"
                    "Ex-Ante Real Yield: %{customdata[1]:.2f}%<br>"
                    "Credit Spread: %{customdata[2]:.2f} pp<extra></extra>"
                ),
            )
        )

    # Full-sample OLS trendline & 1-for-1 Fisher slope benchmark anchored at sample mean
    x_vals = df["expinf10yr"].to_numpy()
    y_vals = df[rating].to_numpy()
    slope, intercept = np.polyfit(x_vals, y_vals, 1)
    x_grid = np.linspace(x_vals.min(), x_vals.max(), 100)

    fig.add_trace(
        go.Scatter(
            x=x_grid,
            y=intercept + slope * x_grid,
            mode="lines",
            name=f"OLS Fit (slope = {slope:.2f})",
            line=dict(color="#0F172A", width=2.2),
            hoverinfo="skip",
        )
    )
    mean_x, mean_y = float(x_vals.mean()), float(y_vals.mean())
    fig.add_trace(
        go.Scatter(
            x=x_grid,
            y=mean_y + 1.0 * (x_grid - mean_x),
            mode="lines",
            name="1-for-1 Fisher Reference (slope = 1.00)",
            line=dict(color="#64748B", width=1.6, dash="dash"),
            hoverinfo="skip",
        )
    )

    # Annotate why OLS slope > 1 (secular r* drop shifts eras vertically)
    fig.add_annotation(
        x=4.9,
        y=13.7 if rating == "baa" else 12.1,
        text="<b>1980s:</b> High real rates (+5.6%)<br>stacked atop high inflation",
        showarrow=False,
        font=dict(size=10.5, color="#991B1B"),
        bgcolor="rgba(254,242,242,0.9)",
        bordercolor="#FECACA",
        borderwidth=1,
    )
    fig.add_annotation(
        x=1.8,
        y=2.6 if rating == "baa" else 1.8,
        text="<b>2008–2021 ZLB/QE:</b> Low real rates (~0.7%)<br>pulled YTM below 1-for-1 line",
        showarrow=False,
        font=dict(size=10.5, color="#1E40AF"),
        bgcolor="rgba(239,246,255,0.9)",
        bordercolor="#BFDBFE",
        borderwidth=1,
    )

    fig.update_xaxes(title_text="Cleveland Fed 10-Year Expected Inflation (%)")
    fig.update_yaxes(title_text=f"{label} Corporate Bond YTM (%)")
    fig.update_layout(hovermode="closest")

    fig = _apply_polish(
        fig,
        title=f"2. Expected Inflation vs. {label} Corporate YTM by Era",
        subtitle="Levels slope exceeds 1.0 because secular real-rate shifts move eras vertically; 1-month differences show near-1:1 Fisher pass-through (1.18)",
        height=540,
    )
    fig.update_layout(
        hovermode="closest",
        legend=dict(orientation="h", yanchor="top", y=-0.16, xanchor="center", x=0.5, font=dict(color="#0F172A", size=11.5)),
        margin=dict(l=64, r=32, t=104, b=118),
    )
    return fig


# ---------------------------------------------------------------------------
# Chart 3: Corporate Spreads & Statutory Tax Changes as Event Lines
# ---------------------------------------------------------------------------
def fig_spreads_and_tax_events(df: pd.DataFrame, date_type: str = "effective") -> go.Figure:
    """Two-panel chart pairing corporate credit spreads with federal tax reform timelines."""
    fig = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.09,
        row_heights=[0.64, 0.36],
        subplot_titles=(
            "Moody's Corporate Credit Spreads vs. 10Y Treasury (percentage points)",
            "US Federal Statutory Tax Rates: Corporate vs. Top Personal (+3.8% NIIT from 2013)",
        ),
    )

    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["spread_baa_10y"],
            name="Baa − 10Y Spread",
            line=dict(color=PALETTE["crimson"], width=2.2),
            hovertemplate="Baa Spread: %{y:.2f} pp<extra></extra>",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["spread_aaa_10y"],
            name="Aaa − 10Y Spread",
            line=dict(color=PALETTE["navy"], width=1.9),
            hovertemplate="Aaa Spread: %{y:.2f} pp<extra></extra>",
        ),
        row=1,
        col=1,
    )

    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["corp_tax_rate"],
            name="Top Federal Corporate Rate (%)",
            line=dict(color=PALETTE["teal"], width=2.4, shape="hv"),
            hovertemplate="Corp Tax Rate: %{y:.1f}%<extra></extra>",
        ),
        row=2,
        col=1,
    )
    fig.add_trace(
        go.Scatter(
            x=df.index,
            y=df["pers_top_eff_interest_rate"],
            name="Top Personal Rate + NIIT (%)",
            line=dict(color=PALETTE["amber"], width=2.0, dash="dot", shape="hv"),
            hovertemplate="Top Personal (+NIIT): %{y:.1f}%<extra></extra>",
        ),
        row=2,
        col=1,
    )

    _add_recession_bands(fig, df, row=1, col=1)
    _add_recession_bands(fig, df, row=2, col=1)

    short_tags = {
        "TRA 1986": "TRA '86<br>Corp 46→34%",
        "OBRA 1993": "OBRA '93<br>Pers 31→39.6%",
        "EGTRRA/JGTRRA 2003": "JGTRRA '03<br>Pers 39.6→35%",
        "ATRA 2012 + NIIT": "ATRA '13<br>+3.8% NIIT",
        "TCJA 2017": "TCJA '17<br>Corp 35→21%",
    }
    y_top = float(df["spread_baa_10y"].max()) * 0.96
    for idx, reform in enumerate(TAX_REFORMS):
        ev_dt = pd.Timestamp(reform[date_type])
        if not (df.index.min() <= ev_dt <= df.index.max()):
            continue
        fig.add_vline(x=ev_dt, line_width=1.3, line_dash="dash", line_color="rgba(13, 138, 126, 0.72)")
        fig.add_annotation(
            x=ev_dt,
            y=y_top if idx % 2 == 0 else y_top * 0.85,
            text=short_tags.get(reform["label"], reform["label"]),
            showarrow=False,
            xanchor="left",
            xshift=4,
            font=dict(size=9.8, color="#0F766E"),
            bgcolor="rgba(240, 253, 250, 0.92)",
            bordercolor="#99F6E4",
            borderwidth=1,
            row=1,
            col=1,
        )

    # Non-tax anomaly callouts (what doesn't fit tax/macro baselines)
    anomalies = [
        ("2002-10-01", "Enron/WorldCom<br>(+1.0 pp resid)", -35, -36),
        ("2008-12-01", "Lehman GFC<br>(6.0 pp peak)", 38, -22),
        ("2017-11-01", "TCJA Front-Run<br>(−0.6 pp resid)", -48, 36),
    ]
    for dt_str, text, ax, ay in anomalies:
        dt = pd.Timestamp(dt_str)
        if df.index.min() <= dt <= df.index.max():
            fig.add_annotation(
                x=dt,
                y=float(df.loc[dt, "spread_baa_10y"]),
                text=text,
                showarrow=True,
                arrowhead=2,
                arrowsize=0.8,
                arrowcolor="#475569",
                ax=ax,
                ay=ay,
                font=dict(size=9.5, color="#1E293B"),
                bgcolor="rgba(255,255,255,0.9)",
                bordercolor="#CBD5E1",
                borderwidth=1,
                row=1,
                col=1,
            )

    fig.update_yaxes(title_text="Credit Spread (pp)", row=1, col=1)
    fig.update_yaxes(title_text="Statutory Rate (%)", range=[15, 56], row=2, col=1)
    mode_lbl = "Effective Dates" if date_type == "effective" else "Enactment Dates"
    fig = _apply_polish(
        fig,
        title=f"3. Corporate Credit Spreads & Major Federal Tax Reforms ({mode_lbl})",
        subtitle="Corporate tax cuts (1986, 2017) align with narrower level spreads (−3.4 bps/pp Baa, p<0.001), while macro/credit shocks dominate spikes",
        height=680,
    )
    fig.update_layout(
        margin=dict(l=64, r=32, t=140, b=60),
        legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="left", x=0.0, font=dict(color="#0F172A", size=11.5)),
    )
    return fig


# ---------------------------------------------------------------------------
# Chart 4: Treasury Yield Curves in High-Inflation vs. Low-Inflation Periods
# ---------------------------------------------------------------------------
def fig_yield_curves_by_inflation(curve_df: pd.DataFrame, regime_col: str = "expinf_regime") -> go.Figure:
    """Average US Treasury yield curves with interquartile bands across inflation regimes."""
    maturities = [
        ("dgs3mo", "3M", 0.25),
        ("dgs1", "1Y", 1.0),
        ("dgs2", "2Y", 2.0),
        ("dgs5", "5Y", 5.0),
        ("dgs10", "10Y", 10.0),
        ("dgs20", "20Y*", 20.0),
        ("dgs30", "30Y", 30.0),
    ]
    x_pos = list(range(len(maturities)))
    x_labels = [m[1] for m in maturities]
    cols = [m[0] for m in maturities]

    order = ["High (>=4.0%)", "Moderate (2.5%-4.0%)", "Low (<2.5%)"]
    fill_rgba = {
        "High (>=4.0%)": "rgba(185, 28, 28, 0.13)",
        "Moderate (2.5%-4.0%)": "rgba(217, 119, 6, 0.13)",
        "Low (<2.5%)": "rgba(29, 78, 216, 0.13)",
    }

    fig = go.Figure()
    for regime in order:
        sub = curve_df.loc[curve_df[regime_col] == regime]
        if sub.empty:
            continue
        means = [float(sub[c].mean()) for c in cols]
        q25 = [float(sub[c].quantile(0.25)) for c in cols]
        q75 = [float(sub[c].quantile(0.75)) for c in cols]
        color = REGIME_COLORS[regime]
        n_mos = len(sub)

        # Shaded interquartile band (25th-75th percentile)
        fig.add_trace(
            go.Scatter(
                x=x_pos + x_pos[::-1],
                y=q75 + q25[::-1],
                fill="toself",
                fillcolor=fill_rgba[regime],
                line=dict(color="rgba(255,255,255,0)"),
                hoverinfo="skip",
                showlegend=False,
                name=f"{regime} IQR",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=x_pos,
                y=means,
                mode="lines+markers",
                name=f"{regime} (n={n_mos} mos)",
                line=dict(color=color, width=3),
                marker=dict(size=8, color=color, line=dict(width=1.5, color="#FFFFFF")),
                customdata=np.stack([q25, q75], axis=-1),
                hovertemplate=(
                    f"<b>{regime}</b><br>"
                    "Maturity: %{x}<br>"
                    "Mean Yield: %{y:.2f}%<br>"
                    "IQR (25th–75th): %{customdata[0]:.2f}% – %{customdata[1]:.2f}%<extra></extra>"
                ),
            )
        )

    fig.update_xaxes(
        tickmode="array",
        tickvals=x_pos,
        ticktext=x_labels,
        title_text="Treasury Constant Maturity (*20Y excludes 1987–1993 Treasury hiatus)",
    )
    fig.update_yaxes(title_text="Average Treasury Yield (%)")

    scheme_lbl = "10-Year Expected Inflation" if regime_col == "expinf_regime" else "Realized CPI YoY Inflation"
    return _apply_polish(
        fig,
        title=f"4. US Treasury Yield Curves by {scheme_lbl} Regime",
        subtitle="Lines show regime averages across 1982–2026; shaded bands show 25th–75th percentile ranges (high inflation shifts the entire curve up & flattens the slope)",
        height=500,
    )


# ---------------------------------------------------------------------------
# Chart 5: Regression Coefficients with 95% HAC Confidence Intervals
# ---------------------------------------------------------------------------
def fig_regression_coefficients(coefs: pd.DataFrame, rob: pd.DataFrame) -> go.Figure:
    """Two-panel forest plot: (A) Credit Spread Drivers (Baa vs Aaa) & (B) Tax/Fisher Robustness."""
    fig = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.18,
        subplot_titles=(
            "A. Credit Spread Drivers (Levels, HAC-12, 95% CI)",
            "B. Corporate Tax Slope Across Specs (pp per +10 pp Tax)",
        ),
    )

    # Panel A: Compare M2a (Baa spread) and M2b (Aaa spread), scaling tax rates per +10 pp
    # so every regressor is displayed in intuitive economic units (percentage points of spread).
    term_specs = [
        ("nfci", "Financial Conditions (NFCI, +1 SD)", 1.0),
        ("usrec", "NBER Recession (0→1)", 1.0),
        ("slope_10y_2y", "Yield Curve Slope (10Y−2Y, +1 pp)", 1.0),
        ("corp_tax_rate", "Corp Tax Rate (+10 pp)", 10.0),
        ("pers_top_eff_interest_rate", "Top Personal+NIIT (+10 pp)", 10.0),
        ("expinf10yr", "10Y Expected Inflation (+1 pp)", 1.0),
    ]

    for model_id, name, color, y_shift in [
        ("M2a_spread_baa_levels", "Baa − 10Y Spread (R²=0.76)", PALETTE["crimson"], 0.14),
        ("M2b_spread_aaa_levels", "Aaa − 10Y Spread (R²=0.73)", PALETTE["navy"], -0.14),
    ]:
        sub = coefs.loc[coefs["model_id"] == model_id].set_index("term")
        xs, err_hi, err_lo, ys, labels, pvals = [], [], [], [], [], []
        for idx, (term, lbl, mult) in enumerate(term_specs):
            row = sub.loc[term]
            c = float(row["coef"]) * mult
            lo = float(row["ci_low_95"]) * mult
            hi = float(row["ci_high_95"]) * mult
            xs.append(c)
            err_hi.append(hi - c)
            err_lo.append(c - lo)
            ys.append(idx + y_shift)
            labels.append(lbl)
            pvals.append(float(row["p_value"]))

        fig.add_trace(
            go.Scatter(
                x=xs,
                y=ys,
                mode="markers",
                name=name,
                marker=dict(color=color, size=9, symbol="circle"),
                error_x=dict(type="data", symmetric=False, array=err_hi, arrayminus=err_lo, color=color, thickness=2),
                customdata=np.stack([labels, pvals], axis=-1),
                hovertemplate="<b>%{customdata[0]}</b><br>Effect: %{x:+.3f} pp<br>HAC p-value: %{customdata[1]:.4f}<extra></extra>",
            ),
            row=1,
            col=1,
        )

    fig.add_vline(x=0, line_width=1.2, line_dash="dash", line_color="#64748B", row=1, col=1)
    fig.update_yaxes(
        tickmode="array",
        tickvals=list(range(len(term_specs))),
        ticktext=[t[1] for t in term_specs],
        autorange="reversed",
        row=1,
        col=1,
    )
    fig.update_xaxes(title_text="Spread Impact (percentage points)", row=1, col=1)

    # Panel B: Corporate tax coefficient robustness across maturities, controls, windows & 12M diff
    rob_specs: list[tuple[str, float, float, float, float, str]] = []
    pick_rob = [
        ("Primary: Baa − 10Y (Full 1982-2026)", "Maturity_Rating_Swap_CorpTax", "Baa − 10Y (Full, Levels)"),
        ("Long-End: Baa − 30Y (Full 1982-2026)", "Maturity_Rating_Swap_CorpTax", "Baa − 30Y (Full, Levels)"),
        ("Long-End: Baa − 20Y (1993-10+)", "Maturity_Rating_Swap_CorpTax", "Baa − 20Y (1993+, Levels)"),
        ("Add VIXCLS control (1990-2026)", "Controls_And_Windows_Spread", "Baa − 10Y + VIX (1990+)"),
        ("High-Grade: Aaa − 10Y (Full 1982-2026)", "Maturity_Rating_Swap_CorpTax", "Aaa − 10Y (Full, Levels)"),
        ("Post-GFC window (2008-2026)", "Controls_And_Windows_Spread", "Baa − 10Y (2008–2026)"),
        ("Pre-COVID window (1982-2019)", "Controls_And_Windows_Spread", "Baa − 10Y (1982–2019)"),
    ]
    for check_name, grp, nice_lbl in pick_rob:
        r = rob.loc[(rob["check_name"] == check_name) & (rob["check_group"] == grp)].iloc[0]
        rob_specs.append((nice_lbl, float(r["coef"]) * 10, float(r["ci_low_95"]) * 10, float(r["ci_high_95"]) * 10, float(r["p_value"]), PALETTE["teal"]))

    # Append 12M Difference Baa spread & 12M Difference Treasury check for full honesty!
    for mid, nice_lbl, col in [
        ("M2g_spread_baa_diff12m", "Baa Spread (12M Diff — Caveat)", PALETTE["amber"]),
        ("M1d_tsy_fisher_diff12m", "10Y Treasury (12M Diff — Null)", PALETTE["muted"]),
    ]:
        r = coefs.loc[(coefs["model_id"] == mid) & (coefs["term"] == "corp_tax_rate")].iloc[0]
        rob_specs.append((nice_lbl, float(r["coef"]) * 10, float(r["ci_low_95"]) * 10, float(r["ci_high_95"]) * 10, float(r["p_value"]), col))

    for idx, (lbl, c, lo, hi, pval, col) in enumerate(rob_specs):
        fig.add_trace(
            go.Scatter(
                x=[c],
                y=[idx],
                mode="markers",
                showlegend=False,
                marker=dict(color=col, size=9.5, symbol="diamond" if "Diff" in lbl else "circle"),
                error_x=dict(type="data", symmetric=False, array=[hi - c], arrayminus=[c - lo], color=col, thickness=2),
                hovertemplate=f"<b>{lbl}</b><br>Effect per +10 pp Corp Tax: {c:+.3f} pp<br>95% CI: [{lo:+.3f}, {hi:+.3f}]<br>p = {pval:.4f}<extra></extra>",
            ),
            row=1,
            col=2,
        )

    fig.add_vline(x=0, line_width=1.2, line_dash="dash", line_color="#64748B", row=1, col=2)
    fig.update_yaxes(
        tickmode="array",
        tickvals=list(range(len(rob_specs))),
        ticktext=[s[0] for s in rob_specs],
        autorange="reversed",
        row=1,
        col=2,
    )
    fig.update_xaxes(title_text="Effect per +10 pp Corp Tax Rate (pp)", row=1, col=2)

    fig = _apply_polish(
        fig,
        title="5. Regression Coefficients & Tax Robustness (95% Newey-West HAC CIs)",
        subtitle="Credit stress (NFCI) and expected inflation dominate spreads; corporate tax effect (+0.34 pp per +10 pp tax) is robust in levels but vanishes in 12M differences",
        height=570,
    )
    fig.update_layout(
        hovermode="closest",
        margin=dict(l=215, r=28, t=142, b=64),
        legend=dict(orientation="h", yanchor="bottom", y=1.07, xanchor="left", x=0.0, font=dict(color="#0F172A", size=11.5)),
    )
    return fig


# ---------------------------------------------------------------------------
# Bonus Diagnostic Chart for Dashboard: Variance Decomposition Bar
# ---------------------------------------------------------------------------
def fig_variance_decomposition(df: pd.DataFrame) -> go.Figure:
    """Compact horizontal bar showing exact covariance shares of YTM variance (1982-2026)."""
    rows = []
    for rating, sp_col, lbl in [("baa", "spread_baa_10y", "Moody's Baa YTM"), ("aaa", "spread_aaa_10y", "Moody's Aaa YTM")]:
        v = float(df[rating].var())
        rows.append(
            {
                "rating": lbl,
                "Ex-Ante 10Y Real Yield": float(df[rating].cov(df["real_yield_10y_exp"])) / v * 100,
                "10Y Expected Inflation": float(df[rating].cov(df["expinf10yr"])) / v * 100,
                "Credit Spread (vs. 10Y)": float(df[rating].cov(df[sp_col])) / v * 100,
            }
        )
    vdf = pd.DataFrame(rows)

    fig = go.Figure()
    for col, color in [
        ("Ex-Ante 10Y Real Yield", PALETTE["navy"]),
        ("10Y Expected Inflation", PALETTE["amber"]),
        ("Credit Spread (vs. 10Y)", PALETTE["crimson"]),
    ]:
        fig.add_trace(
            go.Bar(
                y=vdf["rating"],
                x=vdf[col],
                name=col,
                orientation="h",
                marker_color=color,
                text=[f"{val:+.1f}%" for val in vdf[col]],
                textposition="inside",
                insidetextanchor="middle",
                textfont=dict(color="#FFFFFF", size=12),
            )
        )
    fig.update_layout(barmode="relative")
    fig.add_vline(x=0, line_width=1.2, line_color="#334155")
    fig.update_xaxes(title_text="Share of Total YTM Variance (%, sums to 100%)", range=[-15, 115])
    return _apply_polish(
        fig,
        title="Exact Variance Share Decomposition of Corporate YTM (1982–2026)",
        subtitle="Cov(YTM, Component) / Var(YTM) — Risk-free real yields & expected inflation explain >100% of secular YTM variance; spreads covary slightly negatively",
        height=310,
    )
