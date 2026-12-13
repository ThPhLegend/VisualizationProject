"""Central configuration for FRED series, date range, paths, and tax reforms."""

from __future__ import annotations

from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
RAW_FRED_DIR = DATA_DIR / "raw" / "fred"
RAW_TAX_FILE = DATA_DIR / "raw" / "us_federal_tax_rates.csv"
PROCESSED_DIR = DATA_DIR / "processed"
DOCS_DIR = ROOT_DIR / "docs"

# Core sample window (starts with EXPINF10YR in Jan 1982; raw downloads fetch full history
# so YoY CPI and pre-1982 context are computed cleanly before slicing)
ANALYSIS_START = "1982-01-01"
RAW_FETCH_START = "1975-01-01"

# FRED Series Catalog: id -> metadata
FRED_SERIES: dict[str, dict[str, str]] = {
    # Corporate bond yields & spreads
    "AAA": {
        "col": "aaa",
        "category": "corporate_yield",
        "freq": "monthly",
        "description": "Moody's Seasoned Aaa Corporate Bond Yield (%)",
    },
    "BAA": {
        "col": "baa",
        "category": "corporate_yield",
        "freq": "monthly",
        "description": "Moody's Seasoned Baa Corporate Bond Yield (%)",
    },
    "BAMLC0A0CM": {
        "col": "ig_oas",
        "category": "corporate_spread",
        "freq": "daily",
        "description": "ICE BofA US Corporate Index OAS (%) — FRED rolling 3-yr window (Dec 2023+)",
    },
    "AAA10Y": {
        "col": "fred_aaa10y",
        "category": "corporate_spread",
        "freq": "daily",
        "description": "Moody's Seasoned Aaa Corporate Bond Minus 10-Year Treasury (%)",
    },
    "BAA10Y": {
        "col": "fred_baa10y",
        "category": "corporate_spread",
        "freq": "daily",
        "description": "Moody's Seasoned Baa Corporate Bond Minus 10-Year Treasury (%)",
    },
    # Treasury yields (primary benchmark + robustness + full yield curve)
    "DGS3MO": {
        "col": "dgs3mo",
        "category": "treasury_curve",
        "freq": "daily",
        "description": "3-Month Treasury Constant Maturity Yield (%)",
    },
    "DGS1": {
        "col": "dgs1",
        "category": "treasury_curve",
        "freq": "daily",
        "description": "1-Year Treasury Constant Maturity Yield (%)",
    },
    "DGS2": {
        "col": "dgs2",
        "category": "treasury_curve",
        "freq": "daily",
        "description": "2-Year Treasury Constant Maturity Yield (%)",
    },
    "DGS5": {
        "col": "dgs5",
        "category": "treasury_curve",
        "freq": "daily",
        "description": "5-Year Treasury Constant Maturity Yield (%)",
    },
    "DGS10": {
        "col": "dgs10",
        "category": "treasury_benchmark",
        "freq": "daily",
        "description": "10-Year Treasury Constant Maturity Yield (%) — Primary Benchmark",
    },
    "DGS20": {
        "col": "dgs20",
        "category": "treasury_benchmark",
        "freq": "daily",
        "description": "20-Year Treasury Constant Maturity Yield (%) — Gap 1987-1993",
    },
    "DGS30": {
        "col": "dgs30",
        "category": "treasury_benchmark",
        "freq": "daily",
        "description": "30-Year Treasury Constant Maturity Yield (%) — Continuous (extrapolated 2002-2006)",
    },
    # Inflation expectations, realized inflation, and TIPS real yield
    "EXPINF10YR": {
        "col": "expinf10yr",
        "category": "inflation",
        "freq": "monthly",
        "description": "Cleveland Fed 10-Year Expected Inflation (%) — Primary",
    },
    "MICH": {
        "col": "mich",
        "category": "inflation",
        "freq": "monthly",
        "description": "University of Michigan 1-Year Expected Inflation (%)",
    },
    "T10YIE": {
        "col": "t10yie",
        "category": "inflation",
        "freq": "daily",
        "description": "10-Year Breakeven Inflation Rate (%) — Post-2003",
    },
    "CPIAUCSL": {
        "col": "cpiaucsl",
        "category": "inflation",
        "freq": "monthly",
        "description": "Consumer Price Index for All Urban Consumers (SA, Index 1982-84=100)",
    },
    "DFII10": {
        "col": "dfii10",
        "category": "real_yield",
        "freq": "daily",
        "description": "10-Year TIPS Market Real Yield (%) — Post-2003",
    },
    # Monetary policy, macro, and financial stress controls
    "FEDFUNDS": {
        "col": "fedfunds",
        "category": "policy_control",
        "freq": "monthly",
        "description": "Effective Federal Funds Rate (%)",
    },
    "USREC": {
        "col": "usrec",
        "category": "macro_control",
        "freq": "monthly",
        "description": "NBER-Based US Recession Indicator (0/1)",
    },
    "NFCI": {
        "col": "nfci",
        "category": "credit_control",
        "freq": "weekly",
        "description": "Chicago Fed National Financial Conditions Index (tighter > 0)",
    },
    "VIXCLS": {
        "col": "vixcls",
        "category": "credit_control",
        "freq": "daily",
        "description": "CBOE Volatility Index (VIX) — Post-1990",
    },
}

# Major US federal tax reform milestones (effective date for regime dummies, enactment for event plots)
TAX_REFORMS: list[dict[str, str]] = [
    {
        "code": "post_tra1986",
        "label": "TRA 1986",
        "enacted": "1986-10-01",
        "effective": "1987-01-01",
        "summary": "Tax Reform Act of 1986: corp 46%->34% (40% in 1987), top pers 50%->28%",
    },
    {
        "code": "post_obra1993",
        "label": "OBRA 1993",
        "enacted": "1993-08-01",
        "effective": "1993-01-01",
        "summary": "Omnibus Budget Reconciliation Act of 1993: corp 34%->35%, top pers 31%->39.6%",
    },
    {
        "code": "post_jgtrra2003",
        "label": "EGTRRA/JGTRRA 2003",
        "enacted": "2003-05-01",
        "effective": "2003-01-01",
        "summary": "2001/2003 tax cuts fully phased in: top pers 39.6%->35%",
    },
    {
        "code": "post_atra2013",
        "label": "ATRA 2012 + NIIT",
        "enacted": "2013-01-01",
        "effective": "2013-01-01",
        "summary": "American Taxpayer Relief Act + 3.8% NIIT: top pers 35%->39.6% (+3.8% on interest)",
    },
    {
        "code": "post_tcja2017",
        "label": "TCJA 2017",
        "enacted": "2017-12-01",
        "effective": "2018-01-01",
        "summary": "Tax Cuts and Jobs Act: corp 35%->21%, top pers 39.6%->37% (+3.8% NIIT retained)",
    },
]
