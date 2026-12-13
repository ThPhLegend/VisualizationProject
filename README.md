# US Corporate Bond YTM: Inflation, Taxes, Real Rates & Credit Risk

> **Core Question:** How much of the yield-to-maturity on US corporate bonds is explained by expected inflation and tax policy, after accounting for the risk-free rate and credit risk?

## Key Findings (1982–2026, 539 Monthly Observations)

- **Risk-free rate dominates long-run YTM variance:** Exact covariance decomposition attributes **65.0%** of Moody's Baa YTM variance to ex-ante 10Y real yields, **35.7%** to 10Y expected inflation, and **−0.7%** to credit spreads (**70.5% / 38.7% / −9.2%** for Aaa).
- **Expected inflation flows through Treasuries, not spreads:** In 1-month first differences, 10Y Treasuries respond nearly 1-for-1 (`1.18 pp`, 95% CI `[1.01, 1.35]`) to expected inflation. Conditional on the 10Y Treasury, expected inflation has no significant direct effect on corporate YTM (`p = 0.47` Baa) and slightly compresses credit spreads (`−0.47 pp`).
- **Corporate tax cuts align modestly with narrower level spreads:** Controlling for financial stress (`NFCI`), recessions, inflation, and curve slope, a 1 pp lower statutory corporate tax rate corresponds to **−3.4 bps** narrower Baa spreads (`p < 0.001`) and **−2.4 bps** narrower Aaa spreads across 10Y/20Y/30Y benchmarks—but vanishes in 12-month differences (`p = 0.63`) and adds `< 0.5%` incremental $R^2$ to total corporate YTM.

## View the Visualizations

- **Instant (no server):** Open `outputs/phase5/report.html` in any browser for all 5 interactive charts + the live yield & after-tax simulator.
- **Full interactive app:** Run `uv run streamlit run app.py` and visit `http://localhost:8501`.

## Project Structure

```text
VisualizationProject/
├── pyproject.toml                       # Python dependencies (managed via uv)
├── app.py                               # Phase 5: Interactive Streamlit dashboard & yield/tax simulator
├── docs/
│   ├── project_spec.md                  # Phase 1: Core question, pre-registered hypotheses, series & assumptions
│   └── phase4_findings.md               # Phase 4: Full econometric write-up, robustness & caveats
├── data/
│   ├── raw/
│   │   ├── fred/                        # Raw CSVs downloaded directly from FRED (21 series)
│   │   └── us_federal_tax_rates.csv     # Curated annual US federal statutory corporate & top personal tax rates
│   └── processed/
│       ├── monthly_dataset.csv          # Phase 3: Master aligned monthly panel (1982-01 to 2026-11, 539 mos)
│       ├── monthly_dataset.parquet      # Typed Parquet copy for fast loading
│       ├── yield_curve_monthly.csv      # Monthly Treasury maturity curve (3M to 30Y)
│       └── data_dictionary.md           # Auto-generated schema, coverage dates & QA report
├── outputs/
│   ├── phase4/                          # Regression tables, ECM, Chow breaks, residuals & EDA HTML plots
│   └── phase5/
│       ├── report.html                  # Standalone interactive HTML report (all 5 core charts + live simulator)
│       └── charts/                      # Individual interactive Plotly HTML charts (00–05)
└── src/
    ├── config.py                        # Series definitions, paths, and tax reform milestones
    ├── fetch_fred.py                    # Phase 2: Public FRED CSV downloader + coverage check
    ├── build_dataset.py                 # Phase 3: Cleaning, monthly alignment, derived variables & QA
    ├── analyze.py                       # Phase 4: Descriptive comparisons, HAC/diff/ECM regressions, Chow & anomalies
    ├── charts.py                        # Phase 5: Reusable publication-grade Plotly figure builders
    └── export_report.py                 # Phase 5: Exports standalone HTML charts & interactive report.html
```

## Quickstart

```powershell
# 1. Create virtual environment & install dependencies
uv sync

# 2. Download all 21 FRED series (no API key required)
uv run python src/fetch_fred.py

# 3. Clean, align to monthly frequency, and build the master dataset
uv run python src/build_dataset.py

# 4. Run Phase 4 exploratory charts, HAC/differenced/ECM regressions & robustness tests
uv run python src/analyze.py

# 5. Export standalone Phase 5 HTML charts & interactive report
uv run python src/export_report.py

# 6. Launch the interactive Streamlit dashboard locally
uv run streamlit run app.py
```

## Roadmap

- [x] **Phase 1:** Project definition, pre-registered hypotheses, series catalog, and methodological assumptions (`docs/project_spec.md`)
- [x] **Phase 2:** Automated FRED collection (`src/fetch_fred.py`) + statutory tax rate table (`data/raw/us_federal_tax_rates.csv`)
- [x] **Phase 3:** Monthly alignment, spread & real yield construction, tax indicators, and data dictionary (`src/build_dataset.py`)
- [x] **Phase 4:** Exploratory analysis, regime & tax-event comparisons, HAC/differenced/ECM regressions, robustness & structural breaks (`src/analyze.py`, `docs/phase4_findings.md`)
- [x] **Phase 5:** 5 core polished Plotly charts, standalone interactive HTML report (`outputs/phase5/report.html`), and Streamlit dashboard + yield/tax simulator (`app.py`)
