"""Phase 5 Interactive Dashboard: US Corporate Bond YTM Decomposition & Tax Simulator.

Launch locally with:
    uv run streamlit run app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.charts import (
    PALETTE,
    fig_inflation_vs_ytm,
    fig_regression_coefficients,
    fig_spreads_and_tax_events,
    fig_variance_decomposition,
    fig_yield_curves_by_inflation,
    fig_ytm_decomposition,
    load_all_inputs,
)

st.set_page_config(
    page_title="US Corporate Bond YTM Explorer (1982–2026)",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data
def get_data() -> dict[str, pd.DataFrame]:
    return load_all_inputs()


data = get_data()
df_full = data["df"]
curve_full = data["curve"]
coefs = data["coefs"]
rob = data["rob"]
ecm = data["ecm"]
tax_ev = data["tax_ev"]
regimes = data["regimes"]
anomalies = data["anomalies"]

# --- Sidebar Controls ---
st.sidebar.title("Dashboard Controls")
st.sidebar.caption("Filter the 1982–2026 monthly bond dataset and switch specifications.")

rating_label = st.sidebar.radio("Corporate Bond Rating", ["Moody's Baa", "Moody's Aaa"], index=0)
rating = "baa" if "Baa" in rating_label else "aaa"

min_yr, max_yr = int(df_full.index.year.min()), int(df_full.index.year.max())
year_range = st.sidebar.slider("Sample Window (Years)", min_yr, max_yr, (min_yr, max_yr))

tax_date_mode = st.sidebar.radio(
    "Tax Reform Event Lines",
    ["Effective Dates", "Enactment Dates"],
    index=0,
    help="Compare statutory effective dates (e.g., Jan 1993 / Jan 2018) vs. legislative enactment dates (Aug 1993 / Dec 2017).",
)
date_type = "effective" if "Effective" in tax_date_mode else "enacted"

curve_scheme_label = st.sidebar.radio(
    "Yield Curve Inflation Regimes",
    ["10Y Expected Inflation (Cleveland Fed)", "Realized CPI YoY"],
    index=0,
)
curve_scheme = "expinf_regime" if "Expected" in curve_scheme_label else "cpi_regime"

df = df_full.loc[f"{year_range[0]}-01-01":f"{year_range[1]}-12-31"].copy()
curve = curve_full.loc[f"{year_range[0]}-01-01":f"{year_range[1]}-12-31"].copy()

st.sidebar.markdown("---")
st.sidebar.markdown(
    "**Data Sources:** FRED (Moody's `AAA`/`BAA`, US Treasury `DGS*`, Cleveland Fed `EXPINF10YR`, "
    "BLS `CPIAUCSL`, Chicago Fed `NFCI`, NBER `USREC`) & US Federal Statutory Tax Schedules."
)

# --- Header ---
st.title("What Drives US Corporate Bond Yields? (1982–2026)")
st.markdown(
    "> **Core Question:** *How much of the yield-to-maturity on US corporate bonds is explained by "
    "expected inflation and tax policy, after accounting for the risk-free rate and credit risk?*"
)

# Dynamic KPI strip for the selected rating & window
var_y = float(df[rating].var())
sp_col = f"spread_{rating}_10y"
real_share = float(df[rating].cov(df["real_yield_10y_exp"])) / var_y * 100.0 if var_y > 0 else 0.0
inf_share = float(df[rating].cov(df["expinf10yr"])) / var_y * 100.0 if var_y > 0 else 0.0
sp_share = float(df[rating].cov(df[sp_col])) / var_y * 100.0 if var_y > 0 else 0.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Sample Window", f"{df.index.min().strftime('%Y-%m')} → {df.index.max().strftime('%Y-%m')}", f"{len(df)} months")
k2.metric(f"{rating_label} Variance: Real + ExpInf", f"{real_share + inf_share:.1f}%", f"Real {real_share:.1f}% | Inf {inf_share:.1f}%")
k3.metric("Fisher Pass-Through (1M Diff)", "1.18 pp", "95% CI: [1.01, 1.35] (near 1-for-1)")
corp_bps = "−3.4 bps/pp" if rating == "baa" else "−2.4 bps/pp"
inc_r2 = "+0.48% R²" if rating == "baa" else "+0.20% R²"
k4.metric(f"Corp Tax Level Effect ({rating.upper()})", corp_bps, f"p<0.001 in levels | {inc_r2} in YTM")

# --- Tabs ---
tab_story, tab_reg, tab_sim, tab_tables = st.tabs(
    [
        "1. Core Visualizations",
        "2. Regressions, ECM & Robustness",
        "3. Interactive Yield & Tax Simulator",
        "4. Data & Event Tables",
    ]
)

with tab_story:
    st.plotly_chart(fig_ytm_decomposition(df, rating=rating), width="stretch", theme=None)
    st.info(
        f"**Caption:** Exact additive breakdown of {rating_label} YTM into Ex-Ante 10Y Real Yield + 10Y Expected Inflation + Credit Spread. "
        f"Across {year_range[0]}–{year_range[1]}, the risk-free real yield ({real_share:.1f}%) and expected inflation ({inf_share:.1f}%) explain "
        f"virtually all multi-decade yield movement, while credit spreads ({sp_share:+.1f}%) drive episodic crisis spikes."
    )

    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(fig_inflation_vs_ytm(df, rating=rating), width="stretch", theme=None)
        st.caption(
            "Secular declines in real rates shifted each era vertically, making the raw levels slope steeper than 1.0. "
            "Differencing removes that trend and restores near 1-for-1 Fisher pass-through (1.18 in Treasuries)."
        )
    with col_b:
        st.plotly_chart(fig_yield_curves_by_inflation(curve, regime_col=curve_scheme), width="stretch", theme=None)
        st.caption(
            "High inflation shifts the entire Treasury curve upward and flattens its slope as monetary policy turns restrictive. "
            "Toggle between 10Y Expected Inflation and Realized CPI YoY in the sidebar."
        )

    st.plotly_chart(fig_spreads_and_tax_events(df, date_type=date_type), width="stretch", theme=None)
    st.caption(
        "Both major corporate tax cuts (TRA 1986 and TCJA 2017) coincided with narrower level spreads—with markets pricing TCJA ahead "
        "of Jan 2018 (Oct–Dec 2017 spreads ran −0.6 pp below baseline). Cyclical credit crises (2002, 2008–09) remain far larger."
    )

with tab_reg:
    st.plotly_chart(fig_variance_decomposition(df_full), width="stretch", theme=None)
    st.plotly_chart(fig_regression_coefficients(coefs, rob), width="stretch", theme=None)

    st.markdown(
        """
        **Reading the Coefficient Plot:**
        - **Financial stress (`NFCI`)** has a **5× stronger** impact on Baa spreads (`+0.65` pp) than Aaa spreads (`+0.13` pp).
        - **Expected inflation** enters corporate YTM through Treasuries and **compresses** credit spreads (`−0.47` pp Baa, `−0.40` pp Aaa).
        - **Statutory corporate tax rate** carries a consistent `+0.31` to `+0.34` pp per `+10` pp rate across `10Y`, `20Y`, `30Y`, `VIX`, and subsample level specs—**but loses significance in 12-month differences (`p = 0.63`)**, keeping our causal claims appropriately cautious.
        """
    )

    st.subheader("Error-Correction Models (ECM) & Speed of Adjustment")
    st.dataframe(ecm, width="stretch", hide_index=True)

    st.subheader("Largest Model Residuals (What Doesn't Fit)")
    st.dataframe(anomalies, width="stretch", hide_index=True)

with tab_sim:
    st.subheader("Interactive Corporate Bond Yield & After-Tax Simulator")
    st.markdown(
        "Test how changes in **expected inflation**, **real risk-free rates**, **credit risk**, and **federal + state tax policy** "
        "flow through to pre-tax nominal YTM, after-tax nominal YTM, after-tax real return, and the Treasury vs. Corporate after-tax spread."
    )

    c_left, c_right = st.columns([1.05, 1.25], gap="large")
    with c_left:
        sim_real = st.slider("Ex-Ante 10Y Real Risk-Free Rate (%)", -1.0, 6.0, 2.0, 0.1)
        sim_inf = st.slider("10Y Expected Inflation (%)", 1.0, 6.5, 2.4, 0.1)
        sim_base_spread = st.slider("Base Credit Spread at 21% Corp Tax (pp)", 0.40, 5.50, 1.65 if rating == "baa" else 1.00, 0.05)
        sim_corp_tax = st.slider("Federal Corporate Tax Rate (%)", 15.0, 46.0, 21.0, 1.0)
        sim_pers_tax = st.slider("Investor Federal Marginal Tax Rate (%)", 15.0, 50.0, 37.0, 0.5)
        sim_state_tax = st.slider("State & Local Marginal Tax Rate (% — Corp only; Treasuries exempt)", 0.0, 13.3, 5.0, 0.5)

        use_niit = st.checkbox("Include 3.8% ACA Net Investment Income Tax (NIIT)", value=True)
        use_emp_channel = st.checkbox(
            f"Apply empirical corporate-tax spread channel ({'+3.43' if rating == 'baa' else '+2.38'} bps per +1 pp vs. 21% baseline)",
            value=True,
        )

    slope_tax = 0.0343 if rating == "baa" else 0.0238
    tax_spread_adj = (sim_corp_tax - 21.0) * slope_tax if use_emp_channel else 0.0
    sim_spread = max(0.10, sim_base_spread + tax_spread_adj)

    tsy_nom = sim_real + sim_inf
    corp_nom = tsy_nom + sim_spread

    fed_eff = (sim_pers_tax + (3.8 if use_niit else 0.0)) / 100.0
    corp_comb_tax = min(0.65, fed_eff + sim_state_tax / 100.0)

    at_tsy = tsy_nom * (1.0 - fed_eff)
    at_corp = corp_nom * (1.0 - corp_comb_tax)
    at_real_corp = at_corp - sim_inf
    at_real_tsy = at_tsy - sim_inf
    at_spread_adv = at_corp - at_tsy

    with c_right:
        m1, m2 = st.columns(2)
        m1.metric("Implied Corporate YTM", f"{corp_nom:.2f}%", f"10Y Tsy {tsy_nom:.2f}% + Spread {sim_spread:.2f} pp")
        m2.metric("After-Tax Corporate YTM", f"{at_corp:.2f}%", f"Tax drag −{corp_nom - at_corp:.2f} pp ({corp_comb_tax*100:.1f}% tax)")

        m3, m4 = st.columns(2)
        m3.metric("After-Tax Real Corp Yield", f"{at_real_corp:+.2f}%", f"After-tax real Tsy: {at_real_tsy:+.2f}%")
        m4.metric(
            "After-Tax Spread vs. Treasury",
            f"{at_spread_adv * 100:+.0f} bps",
            f"Pre-tax spread: +{sim_spread * 100:.0f} bps (state tax erodes {(sim_spread - at_spread_adv)*100:.0f} bps)",
        )

        # Visual breakdown bar chart
        sim_fig = go.Figure()
        categories = ["10Y Treasury<br>(Pre-Tax)", "Corporate Bond<br>(Pre-Tax)", "10Y Treasury<br>(After-Tax)", "Corporate Bond<br>(After-Tax)"]
        sim_fig.add_trace(
            go.Bar(
                name="Ex-Ante Real / After-Tax Keep",
                x=categories,
                y=[sim_real, sim_real, at_tsy, at_corp],
                marker_color=[PALETTE["navy"], PALETTE["navy"], PALETTE["teal"], PALETTE["teal"]],
                text=[f"{v:.2f}%" for v in [sim_real, sim_real, at_tsy, at_corp]],
                textposition="inside",
            )
        )
        sim_fig.add_trace(
            go.Bar(
                name="Expected Inflation",
                x=categories,
                y=[sim_inf, sim_inf, 0, 0],
                marker_color=PALETTE["amber"],
                text=[f"{sim_inf:.2f}%", f"{sim_inf:.2f}%", "", ""],
                textposition="inside",
            )
        )
        sim_fig.add_trace(
            go.Bar(
                name="Credit Spread",
                x=categories,
                y=[0, sim_spread, 0, 0],
                marker_color=PALETTE["crimson"],
                text=["", f"{sim_spread:.2f}%", "", ""],
                textposition="inside",
            )
        )
        sim_fig.add_trace(
            go.Bar(
                name="Tax Drag (Federal + State)",
                x=categories,
                y=[0, 0, tsy_nom - at_tsy, corp_nom - at_corp],
                marker_color=PALETTE["muted"],
                text=["", "", f"−{tsy_nom - at_tsy:.2f}%", f"−{corp_nom - at_corp:.2f}%"],
                textposition="inside",
            )
        )
        sim_fig.update_layout(
            barmode="relative",
            height=380,
            margin=dict(l=48, r=20, t=54, b=44),
            yaxis_title="Yield (%)",
            template="plotly_white",
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            font=dict(color="#0F172A", size=12),
            legend=dict(orientation="h", y=1.14, x=0.0, font=dict(color="#0F172A", size=11.5)),
        )
        sim_fig.update_xaxes(tickfont=dict(color="#0F172A", size=11.5))
        sim_fig.update_yaxes(tickfont=dict(color="#0F172A", size=11.5), title_font=dict(color="#0F172A", size=12.5))
        st.plotly_chart(sim_fig, width="stretch", theme=None)

with tab_tables:
    st.subheader("Inflation Regime Summary (1982–2026)")
    st.dataframe(regimes, width="stretch", hide_index=True)

    st.subheader("Before vs. After Major Tax Reforms (±12m & ±24m Windows)")
    win_filter = st.radio("Event Window", [12, 24], horizontal=True, format_func=lambda x: f"±{x} months")
    ev_show = tax_ev.loc[(tax_ev["window_months"] == win_filter) & (tax_ev["date_type"] == date_type)]
    st.dataframe(ev_show, width="stretch", hide_index=True)

    st.subheader("Download Clean Monthly Dataset")
    st.download_button(
        "Download Filtered Monthly Dataset (CSV)",
        data=df.to_csv().encode("utf-8"),
        file_name=f"corporate_bond_ytm_{year_range[0]}_{year_range[1]}.csv",
        mime="text/csv",
    )
