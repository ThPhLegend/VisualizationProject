"""Phase 3: Clean, align to monthly frequency, construct derived variables, and validate.

Usage:
    uv run python src/build_dataset.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import (
    ANALYSIS_START,
    FRED_SERIES,
    PROCESSED_DIR,
    RAW_FRED_DIR,
    RAW_TAX_FILE,
    TAX_REFORMS,
)


def load_fred_monthly(series_id: str, meta: dict[str, str]) -> pd.Series:
    """Load a raw FRED CSV and align it to Month-Start (MS) arithmetic monthly mean."""
    csv_path = RAW_FRED_DIR / f"{series_id}.csv"
    if not csv_path.exists():
        raise FileNotFoundError(
            f"Missing raw FRED file: {csv_path}. Run `uv run python src/fetch_fred.py` first."
        )

    df = pd.read_csv(csv_path)
    df.columns = ["date", "value"]
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["date"]).set_index("date").sort_index()

    freq = meta["freq"]
    if freq == "monthly":
        # Snap monthly dates to Month-Start (YYYY-MM-01) and average if duplicate stamps exist
        s = df["value"].copy()
        s.index = s.index.to_period("M").to_timestamp(how="start")
        s = s.groupby(level=0).mean()
    else:
        # Daily or weekly: calendar-month arithmetic average (consistent with FRED monthly yields)
        s = df["value"].resample("MS").mean()

    s.name = meta["col"]
    return s


def assign_era(dt: pd.Timestamp) -> str:
    """Classify each month into a clean macroeconomic/policy era for Phase 4-5 visualizations."""
    y = dt.year
    if y <= 1989:
        return "1982-1989 Volcker Disinflation"
    if y <= 2000:
        return "1990-2000 Great Moderation"
    if y <= 2007:
        return "2001-2007 Pre-GFC Cycle"
    if y <= 2019:
        return "2008-2019 GFC & ZLB/QE"
    if y <= 2023:
        return "2020-2023 COVID & Inflation Surge"
    return "2024-Present Normalization"


def assign_inflation_regime(expinf: float) -> str:
    """Bucket 10-year expected inflation into transparent economic regimes."""
    if pd.isna(expinf):
        return "Unknown"
    if expinf >= 4.0:
        return "High (>=4.0%)"
    if expinf >= 2.5:
        return "Moderate (2.5%-4.0%)"
    return "Low (<2.5%)"


def build_monthly_dataset() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str]]:
    """Construct the master monthly dataset, yield curve table, and QA diagnostics."""
    series_list = [load_fred_monthly(sid, meta) for sid, meta in FRED_SERIES.items()]
    full_df = pd.concat(series_list, axis=1).sort_index()
    full_df.index.name = "date"

    # Compute realized 12-month CPI inflation BEFORE slicing to 1982-01 so Jan 1982 is populated
    full_df["cpi_yoy_pct"] = full_df["cpiaucsl"].pct_change(12, fill_method=None) * 100.0

    # Merge annual statutory federal tax schedule BEFORE slicing to 1982-01 so
    # month-over-month tax jumps (e.g., ERTA 1981 drop from 70%->50% on 1982-01) are exact
    tax_df = pd.read_csv(RAW_TAX_FILE)
    full_df["year"] = full_df.index.year
    full_df = full_df.reset_index().merge(
        tax_df[["year", "corp_tax_rate", "pers_top_rate", "niit_rate", "regime_label"]],
        on="year",
        how="left",
    )
    full_df = full_df.rename(columns={"regime_label": "tax_regime_label"}).set_index("date")
    full_df["pers_top_eff_interest_rate"] = full_df["pers_top_rate"] + full_df["niit_rate"]

    # Tax change indicators computed over full pre-sliced history
    full_df["d_corp_tax_rate"] = full_df["corp_tax_rate"].diff()
    full_df["d_pers_top_rate"] = full_df["pers_top_rate"].diff()
    full_df["d_pers_top_eff_rate"] = full_df["pers_top_eff_interest_rate"].diff()

    # Determine end of clean core window (latest month where primary YTM, Treasury, and expected inflation exist)
    core_required = ["aaa", "baa", "dgs10", "expinf10yr"]
    valid_core_mask = full_df[core_required].notna().all(axis=1)
    analysis_end = full_df.index[valid_core_mask].max()

    df = full_df.loc[ANALYSIS_START:analysis_end].copy()

    if df[["corp_tax_rate", "pers_top_rate", "niit_rate"]].isna().any().any():
        missing_years = sorted(df.loc[df["corp_tax_rate"].isna(), "year"].unique().tolist())
        raise ValueError(
            f"Tax table {RAW_TAX_FILE} is missing statutory rates for years: {missing_years}"
        )

    # Tax reform regime step dummies: both effective date (post_*) and enactment date (enacted_*)
    for reform in TAX_REFORMS:
        eff_dt = pd.Timestamp(reform["effective"])
        enacted_dt = pd.Timestamp(reform["enacted"])
        df[reform["code"]] = (df.index >= eff_dt).astype(int)
        enacted_col = reform["code"].replace("post_", "enacted_")
        df[enacted_col] = (df.index >= enacted_dt).astype(int)

    # Ensure USREC is clean integer 0/1 where available
    if df["usrec"].notna().all():
        df["usrec"] = df["usrec"].round().astype(int)

    # --- Key Derived Variables (Phase 3) ---
    # 1. Credit spreads vs. primary 10Y benchmark and robustness 20Y/30Y benchmarks
    df["spread_aaa_10y"] = df["aaa"] - df["dgs10"]
    df["spread_baa_10y"] = df["baa"] - df["dgs10"]
    df["spread_aaa_20y"] = df["aaa"] - df["dgs20"]
    df["spread_baa_20y"] = df["baa"] - df["dgs20"]
    df["spread_aaa_30y"] = df["aaa"] - df["dgs30"]
    df["spread_baa_30y"] = df["baa"] - df["dgs30"]
    df["baa_aaa_spread"] = df["baa"] - df["aaa"]

    # 2. Real yields (ex-ante primary, ex-post CPI, Michigan survey, market breakeven)
    df["real_yield_10y_exp"] = df["dgs10"] - df["expinf10yr"]
    df["real_yield_10y_cpi"] = df["dgs10"] - df["cpi_yoy_pct"]
    df["real_yield_10y_mich"] = df["dgs10"] - df["mich"]
    df["real_yield_10y_breakeven"] = df["dgs10"] - df["t10yie"]
    df["real_aaa_exp"] = df["aaa"] - df["expinf10yr"]
    df["real_baa_exp"] = df["baa"] - df["expinf10yr"]

    # 3. Treasury yield curve slopes
    df["slope_10y_2y"] = df["dgs10"] - df["dgs2"]
    df["slope_10y_3m"] = df["dgs10"] - df["dgs3mo"]
    df["slope_20y_10y"] = df["dgs20"] - df["dgs10"]

    # 4. Implied after-tax nominal yields for a top-bracket federal taxpayer on bond interest
    after_tax_factor = 1.0 - df["pers_top_eff_interest_rate"] / 100.0
    df["after_tax_dgs10_top"] = df["dgs10"] * after_tax_factor
    df["after_tax_aaa_top"] = df["aaa"] * after_tax_factor
    df["after_tax_baa_top"] = df["baa"] * after_tax_factor

    # 5. Categorical regime labels for descriptive analysis and charts
    df["era"] = [assign_era(dt) for dt in df.index]
    df["expinf_regime"] = df["expinf10yr"].map(assign_inflation_regime)
    df["cpi_regime"] = df["cpi_yoy_pct"].map(assign_inflation_regime)

    # --- QA Assertions & Cross-Checks ---
    qa: dict[str, str] = {}
    qa["sample_window"] = f"{df.index.min().strftime('%Y-%m-%d')} to {df.index.max().strftime('%Y-%m-%d')} ({len(df)} months)"

    # Exact additive identity checks
    err_aaa = (df["real_yield_10y_exp"] + df["expinf10yr"] + df["spread_aaa_10y"] - df["aaa"]).abs().max()
    err_baa = (df["real_yield_10y_exp"] + df["expinf10yr"] + df["spread_baa_10y"] - df["baa"]).abs().max()
    assert err_aaa < 1e-10, f"Aaa additive identity failed: max error {err_aaa}"
    assert err_baa < 1e-10, f"Baa additive identity failed: max error {err_baa}"
    qa["identity_check"] = f"PASS (max abs residual: Aaa={err_aaa:.2e}, Baa={err_baa:.2e})"

    # Core completeness check
    core_cols = [
        "aaa", "baa", "dgs10", "expinf10yr", "cpi_yoy_pct", "fedfunds",
        "usrec", "nfci", "corp_tax_rate", "pers_top_rate",
        "spread_aaa_10y", "spread_baa_10y", "real_yield_10y_exp",
    ]
    missing_core = {c: int(df[c].isna().sum()) for c in core_cols if df[c].isna().any()}
    qa["core_missing"] = "PASS (0 missing across all 13 core columns)" if not missing_core else f"WARN: {missing_core}"

    # Cross-check constructed 10Y spreads against FRED's official AAA10Y / BAA10Y
    ov_aaa = df[["spread_aaa_10y", "fred_aaa10y"]].dropna()
    ov_baa = df[["spread_baa_10y", "fred_baa10y"]].dropna()
    qa["fred_spread_crosscheck"] = (
        f"Aaa corr={ov_aaa.corr().iloc[0,1]:.5f} (MAE={(ov_aaa['spread_aaa_10y']-ov_aaa['fred_aaa10y']).abs().mean():.4f} pp); "
        f"Baa corr={ov_baa.corr().iloc[0,1]:.5f} (MAE={(ov_baa['spread_baa_10y']-ov_baa['fred_baa10y']).abs().mean():.4f} pp)"
    )

    # Cross-check DGS10 - T10YIE against DFII10 (TIPS real yield)
    ov_tips = df[["real_yield_10y_breakeven", "dfii10"]].dropna()
    qa["tips_crosscheck"] = (
        f"DGS10-T10YIE vs DFII10 corr={ov_tips.corr().iloc[0,1]:.5f} "
        f"(MAE={(ov_tips['real_yield_10y_breakeven']-ov_tips['dfii10']).abs().mean():.4f} pp, n={len(ov_tips)})"
    )

    # Build clean Treasury yield-curve panel for Phase 5 high- vs low-inflation curve chart
    curve_cols = ["dgs3mo", "dgs1", "dgs2", "dgs5", "dgs10", "dgs20", "dgs30"]
    curve_df = df[
        curve_cols + ["expinf10yr", "expinf_regime", "cpi_yoy_pct", "cpi_regime", "fedfunds", "usrec", "era"]
    ].copy()

    return df, curve_df, qa


def write_data_dictionary(df: pd.DataFrame, qa: dict[str, str], out_path: Path) -> None:
    """Generate a markdown data dictionary with coverage dates, missingness, and summary stats."""
    descriptions: dict[str, str] = {meta["col"]: meta["description"] for meta in FRED_SERIES.values()}
    descriptions.update(
        {
            "year": "Calendar year",
            "cpi_yoy_pct": "Realized 12-month headline CPI inflation (% YoY, from CPIAUCSL)",
            "corp_tax_rate": "Top US federal statutory corporate income tax rate (%)",
            "pers_top_rate": "Top US federal statutory marginal personal income tax rate (%)",
            "niit_rate": "ACA Net Investment Income Tax rate on high-income bond interest (%, 3.8% from 2013)",
            "pers_top_eff_interest_rate": "Top federal statutory tax rate on bond interest (pers_top_rate + niit_rate, %)",
            "tax_regime_label": "Statutory federal tax regime label",
            "post_tra1986": "Step dummy = 1 from 1987-01 onward (TRA 1986 effective)",
            "enacted_tra1986": "Step dummy = 1 from 1986-10 onward (TRA 1986 enacted)",
            "post_obra1993": "Step dummy = 1 from 1993-01 onward (OBRA 1993 effective)",
            "enacted_obra1993": "Step dummy = 1 from 1993-08 onward (OBRA 1993 enacted)",
            "post_jgtrra2003": "Step dummy = 1 from 2003-01 onward (JGTRRA 2003 effective)",
            "enacted_jgtrra2003": "Step dummy = 1 from 2003-05 onward (JGTRRA 2003 enacted)",
            "post_atra2013": "Step dummy = 1 from 2013-01 onward (ATRA 2012 + NIIT effective)",
            "enacted_atra2013": "Step dummy = 1 from 2013-01 onward (ATRA 2012 + NIIT enacted)",
            "post_tcja2017": "Step dummy = 1 from 2018-01 onward (TCJA 2017 effective)",
            "enacted_tcja2017": "Step dummy = 1 from 2017-12 onward (TCJA 2017 enacted)",
            "d_corp_tax_rate": "Month-over-month change in statutory corporate tax rate (pp)",
            "d_pers_top_rate": "Month-over-month change in top personal marginal tax rate (pp)",
            "d_pers_top_eff_rate": "Month-over-month change in top effective personal rate on bond interest (pp)",
            "spread_aaa_10y": "Moody's Aaa yield minus 10Y Treasury yield (pp) — Primary Aaa spread",
            "spread_baa_10y": "Moody's Baa yield minus 10Y Treasury yield (pp) — Primary Baa spread",
            "spread_aaa_20y": "Moody's Aaa yield minus 20Y Treasury yield (pp) — Robustness (gap 1987-1993)",
            "spread_baa_20y": "Moody's Baa yield minus 20Y Treasury yield (pp) — Robustness (gap 1987-1993)",
            "spread_aaa_30y": "Moody's Aaa yield minus 30Y Treasury yield (pp) — Full-span long-end robustness",
            "spread_baa_30y": "Moody's Baa yield minus 30Y Treasury yield (pp) — Full-span long-end robustness",
            "baa_aaa_spread": "Moody's Baa minus Aaa corporate yield (pp) — Default-tier spread",
            "real_yield_10y_exp": "Ex-ante 10Y real Treasury yield: DGS10 - EXPINF10YR (%)",
            "real_yield_10y_cpi": "Ex-post 10Y real Treasury yield: DGS10 - CPI YoY (%)",
            "real_yield_10y_mich": "Survey-implied 10Y real yield: DGS10 - MICH (%)",
            "real_yield_10y_breakeven": "Market-implied 10Y real yield: DGS10 - T10YIE (%)",
            "real_aaa_exp": "Ex-ante real Aaa corporate yield: AAA - EXPINF10YR (%)",
            "real_baa_exp": "Ex-ante real Baa corporate yield: BAA - EXPINF10YR (%)",
            "slope_10y_2y": "Treasury yield curve slope: 10Y minus 2Y (pp)",
            "slope_10y_3m": "Treasury yield curve slope: 10Y minus 3M (pp)",
            "slope_20y_10y": "Long-end Treasury slope: 20Y minus 10Y (pp)",
            "after_tax_dgs10_top": "After-tax 10Y Treasury yield at top federal bracket (%)",
            "after_tax_aaa_top": "After-tax Aaa corporate yield at top federal bracket (%)",
            "after_tax_baa_top": "After-tax Baa corporate yield at top federal bracket (%)",
            "era": "Macroeconomic/policy era label",
            "expinf_regime": "10Y expected inflation regime bucket (<2.5%, 2.5-4.0%, >=4.0%)",
            "cpi_regime": "Realized CPI YoY inflation regime bucket (<2.5%, 2.5-4.0%, >=4.0%)",
        }
    )

    lines: list[str] = [
        "# Monthly Dataset Data Dictionary & QA Report",
        "",
        f"- **Master Panel:** `data/processed/monthly_dataset.csv` (`monthly_dataset.parquet`)",
        f"- **Yield Curve Panel:** `data/processed/yield_curve_monthly.csv`",
        f"- **Sample Window:** {qa['sample_window']}",
        f"- **Additive YTM Identity Check:** {qa['identity_check']}",
        f"- **Core Column Completeness:** {qa['core_missing']}",
        f"- **FRED Spread Cross-Check:** {qa['fred_spread_crosscheck']}",
        f"- **TIPS Real Yield Cross-Check:** {qa['tips_crosscheck']}",
        "",
        "## Column Coverage & Summary Statistics",
        "",
        "| Column | Non-Null | Missing | First Valid | Last Valid | Min | Median | Max | Description |",
        "|---|---:|---:|---|---|---:|---:|---:|---|",
    ]

    for col in df.columns:
        s = df[col]
        valid = s.dropna()
        n_valid = len(valid)
        n_miss = int(s.isna().sum())
        first_dt = valid.index.min().strftime("%Y-%m") if n_valid else "N/A"
        last_dt = valid.index.max().strftime("%Y-%m") if n_valid else "N/A"
        if pd.api.types.is_numeric_dtype(s) and n_valid:
            vmin = f"{valid.min():.2f}"
            vmed = f"{valid.median():.2f}"
            vmax = f"{valid.max():.2f}"
        else:
            vmin = vmed = vmax = "—"
        desc = descriptions.get(col, "")
        lines.append(
            f"| `{col}` | {n_valid} | {n_miss} | {first_dt} | {last_dt} | {vmin} | {vmed} | {vmax} | {desc} |"
        )

    lines.extend(
        [
            "",
            "## Known Partial-Coverage / Gap Notes",
            "",
            "- `dgs20` (and `spread_*_20y`, `slope_20y_10y`): Discontinued by Treasury from Jan 1987 through Sep 1993 (81 missing months).",
            "- `dgs30` (and `spread_*_30y`): Continuous across all 539 months (`1982-01` to `2026-11`); Treasury published extrapolated 30Y factors during the Feb 2002–Feb 2006 issuance hiatus.",
            "- `cpiaucsl` / `cpi_yoy_pct`: Missing `2025-10` in raw BLS/FRED `CPIAUCSL` (1 missing index month -> 2 missing YoY months: `2025-10` and `2026-10`). Kept un-imputed.",
            "- `mich`: Ends `2026-10` (1-month publication lag vs. Nov 2026 bond yields).",
            "- `vixcls`: Starts Jan 1990 (96 missing months prior to 1990).",
            "- `ig_oas` (`BAMLC0A0CM`): Restricted to a rolling 3-year public window on FRED (`2023-12` to `2026-11`, 36 months) due to ICE Data Indices licensing.",
            "- `t10yie` and `dfii10`: Start Jan 2003 (287 months; used for post-2003 market-based robustness checks).",
            "- `fred_aaa10y` starts Jan 1983 (527 months); `fred_baa10y` starts Jan 1986 (491 months) — both validate our constructed `spread_aaa_10y` and `spread_baa_10y` with corr > 0.99998.",
        ]
    )

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df, curve_df, qa = build_monthly_dataset()

    csv_out = PROCESSED_DIR / "monthly_dataset.csv"
    pq_out = PROCESSED_DIR / "monthly_dataset.parquet"
    curve_out = PROCESSED_DIR / "yield_curve_monthly.csv"
    dict_out = PROCESSED_DIR / "data_dictionary.md"

    df.to_csv(csv_out, float_format="%.6f")
    df.to_parquet(pq_out)
    curve_df.to_csv(curve_out, float_format="%.6f")
    write_data_dictionary(df, qa, dict_out)

    print("Phase 3 build complete!\n")
    for k, v in qa.items():
        print(f"  - {k}: {v}")
    print(f"\nOutputs written:")
    print(f"  - {csv_out} ({df.shape[0]} rows x {df.shape[1]} cols)")
    print(f"  - {pq_out}")
    print(f"  - {curve_out} ({curve_df.shape[0]} rows x {curve_df.shape[1]} cols)")
    print(f"  - {dict_out}")


if __name__ == "__main__":
    main()
