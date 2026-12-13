"""Phase 5: Export the 5 individual core Plotly charts and a polished standalone HTML report.

Usage:
    uv run python src/export_report.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.charts import (
    fig_inflation_vs_ytm,
    fig_regression_coefficients,
    fig_spreads_and_tax_events,
    fig_variance_decomposition,
    fig_yield_curves_by_inflation,
    fig_ytm_decomposition,
    load_all_inputs,
)

OUT_DIR = ROOT / "outputs" / "phase5"
CHARTS_DIR = OUT_DIR / "charts"


def build_report_html(chart_divs: dict[str, str], sample_span: str, n_months: int) -> str:
    """Assemble a clean, responsive standalone HTML report with embedded Plotly charts and live simulator."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>US Corporate Bond YTM: Inflation, Taxes, Real Rates & Credit Risk (1982–2026)</title>
  <script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
  <style>
    :root {{
      --navy: #1B365D;
      --teal: #0D8A7E;
      --amber: #D97706;
      --crimson: #B91C1C;
      --ink: #0F172A;
      --muted: #334155;
      --border: #CBD5E1;
      --bg: #F8FAFC;
      --card: #FFFFFF;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Inter, "Segoe UI", system-ui, -apple-system, sans-serif;
      background: var(--bg);
      color: var(--ink);
      line-height: 1.6;
    }}
    header {{
      background: linear-gradient(135deg, #0B1220 0%, #162E52 68%, #0B5E57 100%);
      color: #FFFFFF;
      padding: 48px 24px 44px;
    }}
    .container {{
      max-width: 1180px;
      margin: 0 auto;
      padding: 0 20px;
    }}
    header .eyebrow {{
      text-transform: uppercase;
      letter-spacing: 0.12em;
      font-size: 12.5px;
      font-weight: 700;
      color: #CCFBF1;
      margin-bottom: 10px;
    }}
    header h1 {{
      margin: 0 0 12px;
      font-size: 34px;
      line-height: 1.2;
      font-weight: 800;
      color: #FFFFFF;
    }}
    header p.question {{
      margin: 0;
      max-width: 860px;
      font-size: 16.5px;
      color: #F8FAFC;
    }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 16px;
      margin: -26px auto 32px;
    }}
    .kpi {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 18px 20px;
      box-shadow: 0 6px 20px rgba(15, 23, 42, 0.06);
    }}
    .kpi .label {{
      font-size: 11.5px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--muted);
    }}
    .kpi .value {{
      font-size: 26px;
      font-weight: 800;
      color: var(--navy);
      margin: 4px 0 2px;
    }}
    .kpi .sub {{
      font-size: 12.5px;
      color: var(--muted);
    }}
    section.card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 24px 26px 22px;
      margin-bottom: 26px;
      box-shadow: 0 4px 16px rgba(15, 23, 42, 0.04);
    }}
    .caption {{
      margin-top: 12px;
      padding: 12px 16px;
      background: #F8FAFC;
      border-left: 4px solid var(--navy);
      border-radius: 0 8px 8px 0;
      font-size: 13.8px;
      color: #334155;
    }}
    .caption strong {{ color: var(--ink); }}
    h2.section-title {{
      margin: 0 0 8px;
      font-size: 21px;
      color: var(--navy);
    }}
    .sim-grid {{
      display: grid;
      grid-template-columns: 1.15fr 1fr;
      gap: 26px;
      margin-top: 14px;
    }}
    @media (max-width: 860px) {{
      .sim-grid {{ grid-template-columns: 1fr; }}
    }}
    .slider-row {{
      margin-bottom: 14px;
    }}
    .slider-row label {{
      display: flex;
      justify-content: space-between;
      font-size: 13.5px;
      font-weight: 600;
      margin-bottom: 4px;
      color: #1E293B;
    }}
    .slider-row input[type=range] {{
      width: 100%;
      accent-color: var(--navy);
    }}
    .sim-metrics {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
      margin-bottom: 16px;
    }}
    .sim-box {{
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 14px;
      background: #F8FAFC;
    }}
    .sim-box .k {{ font-size: 11.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; }}
    .sim-box .v {{ font-size: 23px; font-weight: 800; color: var(--navy); margin-top: 2px; }}
    .sim-box .d {{ font-size: 12px; color: var(--muted); }}
    .bar-stack {{
      height: 30px;
      display: flex;
      border-radius: 8px;
      overflow: hidden;
      margin: 8px 0 6px;
      border: 1px solid var(--border);
    }}
    .bar-seg {{
      display: flex;
      align-items: center;
      justify-content: center;
      color: #FFF;
      font-size: 11.5px;
      font-weight: 700;
      white-space: nowrap;
      overflow: hidden;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 13.5px;
      margin-top: 10px;
    }}
    th, td {{
      text-align: left;
      padding: 10px 12px;
      border-bottom: 1px solid var(--border);
    }}
    th {{
      background: #F1F5F9;
      font-weight: 700;
      color: var(--navy);
    }}
    .badge {{
      display: inline-block;
      padding: 2px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      font-weight: 700;
    }}
    .b-green {{ background: #DCFCE7; color: #166534; }}
    .b-amber {{ background: #FEF3C7; color: #92400E; }}
    footer {{
      text-align: center;
      color: var(--muted);
      font-size: 12.5px;
      padding: 24px 16px 40px;
    }}
  </style>
</head>
<body>
  <header>
    <div class="container">
      <div class="eyebrow">Empirical Bond Market Analysis · {sample_span} ({n_months} Months)</div>
      <h1>What Drives US Corporate Bond Yields?</h1>
      <p class="question">
        <strong>Core Question:</strong> How much of the yield-to-maturity on US corporate bonds is explained by expected inflation and tax policy, after accounting for the risk-free rate and credit risk?
      </p>
    </div>
  </header>

  <main class="container">
    <div class="kpi-grid">
      <div class="kpi">
        <div class="label">Risk-Free Rate Variance Share</div>
        <div class="value">~100%</div>
        <div class="sub">Baa YTM: 65.0% real yield + 35.7% exp. inflation (−0.7% spread)</div>
      </div>
      <div class="kpi">
        <div class="label">Fisher Pass-Through (1M Diff)</div>
        <div class="value">1.18 pp</div>
        <div class="sub">Δ10Y Treasury per +1 pp Δ10Y Exp. Inflation (95% CI: 1.01–1.35)</div>
      </div>
      <div class="kpi">
        <div class="label">Corp Tax Spread Effect (Levels)</div>
        <div class="value">−3.4 bps/pp</div>
        <div class="sub">Baa spread per −1 pp corp rate (p&lt;0.001; vanishes in 12M diff)</div>
      </div>
      <div class="kpi">
        <div class="label">Incremental Tax R² in YTM</div>
        <div class="value">+0.48%</div>
        <div class="sub">Baa R² lifts 98.18% → 98.66% (+0.20% for Aaa)</div>
      </div>
    </div>

    <section class="card">
      {chart_divs["variance"]}
      <div class="caption">
        <strong>Bottom Line:</strong> Over 44 years of monthly US bond data, long-run swings in corporate YTM are overwhelmingly a story of the risk-free rate—roughly two-thirds ex-ante real rates and one-third expected inflation. Credit spreads dominate crisis episodes (2002, 2008–09, 2020) rather than the multi-decade trend.
      </div>
    </section>

    <section class="card">
      {chart_divs["chart1"]}
      <div class="caption">
        <strong>Takeaway:</strong> Moody's Baa YTM fell from over 17% in 1982 to near 3.2% in 2020 before resetting above 5.5% in 2023–2026. Decomposing each month into <em>Ex-Ante 10Y Real Yield + 10Y Expected Inflation + Credit Spread</em> shows that the collapse of real yields (from 5.6% in the 1980s to below zero in 2020–21) and anchored inflation did the heavy lifting, while credit spreads stayed roughly range-bound around 1.5–3.0 pp outside recessions.
      </div>
    </section>

    <section class="card">
      {chart_divs["chart2"]}
      <div class="caption">
        <strong>Takeaway:</strong> Plotting expected inflation against corporate YTM reveals why naive level regressions overestimate the Fisher slope (2.57 in Treasuries, ~2.2 in Baa): each macro era sits on a different real-rate shelf. Once those secular real-rate shifts are differenced out (1-month changes), Treasury yields respond nearly one-for-one (1.18 pp), and conditional on the 10Y Treasury, expected inflation adds no positive premium to corporate YTM (p = 0.47).
      </div>
    </section>

    <section class="card">
      {chart_divs["chart3"]}
      <div class="caption">
        <strong>Takeaway:</strong> Both large federal corporate tax cuts—<strong>TRA 1986</strong> (46%→34%) and <strong>TCJA 2017</strong> (35%→21%)—coincided with statistically significant spread compression (−52 bps and −22 to −30 bps in ±12-month windows; markets even front-ran TCJA in Oct–Dec 2017). Still, cyclical credit shocks (Enron/WorldCom in 2002, Lehman in 2008–09) dwarf tax-driven shifts.
      </div>
    </section>

    <section class="card">
      {chart_divs["chart4"]}
      <div class="caption">
        <strong>Takeaway:</strong> Higher expected inflation shifts the entire US Treasury yield curve upward—from an average 10Y yield of 3.04% in low-inflation months (&lt;2.5%) to 10.87% in high-inflation months (&gt;=4.0%)—and flattens the curve slope as the Federal Reserve holds short-term policy rates restrictive.
      </div>
    </section>

    <section class="card">
      {chart_divs["chart5"]}
      <div class="caption">
        <strong>Takeaway:</strong> Panel A confirms that financial conditions (<code>NFCI</code>) and expected inflation (negative spread compression) are the primary drivers of corporate credit spreads, with Baa sensitivity to <code>NFCI</code> 5× stronger than Aaa. Panel B shows the corporate tax level slope (+0.34 pp per +10 pp tax rate) is remarkably stable across 10Y/20Y/30Y benchmarks, VIX controls, and subsamples—yet disappears in 12-month differences (amber diamond) and is zero in 10Y Treasuries (gray diamond), keeping the causal interpretation disciplined.
      </div>
    </section>

    <section class="card" id="simulator">
      <h2 class="section-title">Interactive Corporate Bond Yield & After-Tax Simulator</h2>
      <p style="margin:0 0 12px;color:#475569;font-size:14px;">
        Adjust expected inflation, real rates, credit spread, and tax rates to see the implied pre-tax nominal YTM, after-tax nominal YTM, after-tax real yield, and the Treasury vs. Corporate after-tax spread (including the state-tax exemption of Treasuries).
      </p>
      <div class="sim-grid">
        <div>
          <div class="slider-row">
            <label><span>Ex-Ante 10Y Real Risk-Free Rate</span><span id="val-real">2.00%</span></label>
            <input type="range" id="in-real" min="-1.0" max="6.0" step="0.1" value="2.0" />
          </div>
          <div class="slider-row">
            <label><span>10Y Expected Inflation</span><span id="val-inf">2.40%</span></label>
            <input type="range" id="in-inf" min="1.0" max="6.5" step="0.1" value="2.4" />
          </div>
          <div class="slider-row">
            <label><span>Base Credit Spread (at 21% Corp Tax)</span><span id="val-spread">1.65 pp (165 bps)</span></label>
            <input type="range" id="in-spread" min="0.4" max="5.5" step="0.05" value="1.65" />
          </div>
          <div class="slider-row">
            <label><span>Federal Corporate Tax Rate (Empirical Spread Channel)</span><span id="val-corp">21.0%</span></label>
            <input type="range" id="in-corp" min="15.0" max="46.0" step="1.0" value="21.0" />
          </div>
          <div class="slider-row">
            <label><span>Investor Top Federal Personal Rate (+3.8% NIIT opt.)</span><span id="val-pers">37.0%</span></label>
            <input type="range" id="in-pers" min="15.0" max="50.0" step="0.5" value="37.0" />
          </div>
          <div class="slider-row">
            <label><span>State & Local Marginal Tax Rate (Corp only; Tsy exempt)</span><span id="val-state">5.0%</span></label>
            <input type="range" id="in-state" min="0.0" max="13.3" step="0.5" value="5.0" />
          </div>
          <div style="display:flex;gap:18px;font-size:13px;margin-top:8px;flex-wrap:wrap;">
            <label><input type="checkbox" id="in-niit" checked /> Include 3.8% ACA NIIT</label>
            <label><input type="checkbox" id="in-emp" checked /> Apply empirical corp-tax spread sensitivity (+3.4 bps/pp vs. 21%)</label>
          </div>
        </div>

        <div>
          <div class="sim-metrics">
            <div class="sim-box">
              <div class="k">Implied Corporate YTM</div>
              <div class="v" id="out-ytm">—</div>
              <div class="d" id="out-tsy-sub">10Y Treasury: —</div>
            </div>
            <div class="sim-box">
              <div class="k">After-Tax Corp YTM</div>
              <div class="v" style="color:#0D8A7E;" id="out-at-ytm">—</div>
              <div class="d" id="out-eff-tax">Combined tax: —</div>
            </div>
            <div class="sim-box">
              <div class="k">After-Tax Real Corp Yield</div>
              <div class="v" id="out-at-real">—</div>
              <div class="d">After-tax YTM minus expected inflation</div>
            </div>
            <div class="sim-box">
              <div class="k">After-Tax Spread vs. Tsy</div>
              <div class="v" style="color:#B91C1C;" id="out-at-adv">—</div>
              <div class="d" id="out-pre-adv">Pre-tax spread: —</div>
            </div>
          </div>
          <div style="font-size:12.5px;font-weight:700;color:#334155;margin-top:8px;">Pre-Tax Corporate YTM Composition</div>
          <div class="bar-stack" id="bar-pre"></div>
          <div style="font-size:12.5px;font-weight:700;color:#334155;margin-top:12px;">After-Tax Nominal Return vs. Tax Drag</div>
          <div class="bar-stack" id="bar-post"></div>
        </div>
      </div>
    </section>

    <section class="card">
      <h2 class="section-title">Pre-Registered Hypothesis Scorecard & Key Caveats</h2>
      <table>
        <thead>
          <tr>
            <th>Hypothesis</th>
            <th>Verdict</th>
            <th>Key Finding & Caveat</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>H1: Fisher Effect in Treasuries</strong></td>
            <td><span class="badge b-amber">Nuanced Support</span></td>
            <td>1M first differences show <strong>1.18 pp</strong> pass-through (CI: 1.01–1.35) and post-2003 10Y breakeven gives <strong>0.72 pp</strong> (CI includes 1.0). Levels slope (2.57) is inflated by secular real-rate decline and Cleveland Fed model construction.</td>
          </tr>
          <tr>
            <td><strong>H2: Inflation Enters via Treasuries</strong></td>
            <td><span class="badge b-green">Confirmed</span></td>
            <td>Conditional on 10Y Treasury, expected inflation is insignificant in corporate YTM (p = 0.47 Baa, p = 0.61 Aaa) and compresses credit spreads (−0.47 pp Baa).</td>
          </tr>
          <tr>
            <td><strong>H3: Tax Policy in Spreads, Not Treasuries</strong></td>
            <td><span class="badge b-amber">Level Signal / Caveat</span></td>
            <td>Corporate tax rate is robustly positive in level spread models (+3.4 bps/pp Baa, +2.4 bps/pp Aaa) and zero in 12M Treasury changes, but loses significance in 12M spread differences (p = 0.63) and adds &lt;0.5% incremental R² to total YTM.</td>
          </tr>
          <tr>
            <td><strong>H4: Cyclical Credit Risk (Baa &gt; Aaa)</strong></td>
            <td><span class="badge b-green">Strongly Confirmed</span></td>
            <td>NFCI financial stress raises Baa spreads by +0.65 pp/unit vs. +0.13 pp for Aaa (5× higher cyclical beta); ECM half-life back to equilibrium is 5.3 months.</td>
          </tr>
        </tbody>
      </table>
    </section>
  </main>

  <footer>
    Data Sources: Federal Reserve Economic Data (FRED — Moody's, US Treasury, Cleveland Fed, BLS, Chicago Fed) &amp; US Federal Statutory Tax Schedules (1982–2026).
  </footer>

  <script>
    function updateSim() {{
      const real = parseFloat(document.getElementById('in-real').value);
      const inf = parseFloat(document.getElementById('in-inf').value);
      const baseSpread = parseFloat(document.getElementById('in-spread').value);
      const corp = parseFloat(document.getElementById('in-corp').value);
      const pers = parseFloat(document.getElementById('in-pers').value);
      const state = parseFloat(document.getElementById('in-state').value);
      const niit = document.getElementById('in-niit').checked ? 3.8 : 0.0;
      const useEmp = document.getElementById('in-emp').checked;

      // Empirical corporate tax spread channel (+0.0343 pp per +1 pp corp rate vs 21% baseline)
      const taxAdjSpread = useEmp ? (corp - 21.0) * 0.0343 : 0.0;
      const spread = Math.max(0.1, baseSpread + taxAdjSpread);

      const tsy = real + inf;
      const ytm = tsy + spread;

      const fedEff = (pers + niit) / 100.0;
      const corpCombTax = Math.min(0.65, (pers + niit + state) / 100.0);

      const atTsy = tsy * (1 - fedEff);       // Treasuries exempt from state/local tax
      const atCorp = ytm * (1 - corpCombTax); // Corporate interest taxed federally + state/local
      const atReal = atCorp - inf;
      const atAdv = atCorp - atTsy;
      const taxDrag = ytm - atCorp;

      document.getElementById('val-real').textContent = real.toFixed(2) + '%';
      document.getElementById('val-inf').textContent = inf.toFixed(2) + '%';
      document.getElementById('val-spread').textContent = baseSpread.toFixed(2) + ' pp (' + Math.round(baseSpread*100) + ' bps)';
      document.getElementById('val-corp').textContent = corp.toFixed(1) + '%' + (useEmp ? ' (adj ' + (taxAdjSpread>=0?'+':'') + Math.round(taxAdjSpread*100) + ' bps)' : '');
      document.getElementById('val-pers').textContent = pers.toFixed(1) + '%';
      document.getElementById('val-state').textContent = state.toFixed(1) + '%';

      document.getElementById('out-ytm').textContent = ytm.toFixed(2) + '%';
      document.getElementById('out-tsy-sub').textContent = '10Y Treasury: ' + tsy.toFixed(2) + '% | Spread: ' + spread.toFixed(2) + ' pp';
      document.getElementById('out-at-ytm').textContent = atCorp.toFixed(2) + '%';
      document.getElementById('out-eff-tax').textContent = 'Corp tax: ' + (corpCombTax*100).toFixed(1) + '% vs. Tsy: ' + (fedEff*100).toFixed(1) + '%';
      document.getElementById('out-at-real').textContent = (atReal>=0?'+':'') + atReal.toFixed(2) + '%';
      document.getElementById('out-at-adv').textContent = (atAdv>=0?'+':'') + (atAdv*100).toFixed(0) + ' bps';
      document.getElementById('out-pre-adv').textContent = 'Pre-tax spread: +' + Math.round(spread*100) + ' bps (After-tax Tsy: ' + atTsy.toFixed(2) + '%)';

      const posReal = Math.max(0, real);
      const totPre = Math.max(0.01, posReal + inf + spread);
      document.getElementById('bar-pre').innerHTML =
        `<div class="bar-seg" style="width:${{(posReal/totPre*100).toFixed(1)}}%;background:#1B365D;">Real ${{real.toFixed(1)}}%</div>` +
        `<div class="bar-seg" style="width:${{(inf/totPre*100).toFixed(1)}}%;background:#D97706;">Inf ${{inf.toFixed(1)}}%</div>` +
        `<div class="bar-seg" style="width:${{(spread/totPre*100).toFixed(1)}}%;background:#B91C1C;">Sprd ${{spread.toFixed(2)}}%</div>`;

      const totPost = Math.max(0.01, atCorp + taxDrag);
      document.getElementById('bar-post').innerHTML =
        `<div class="bar-seg" style="width:${{(atCorp/totPost*100).toFixed(1)}}%;background:#0D8A7E;">Keep ${{atCorp.toFixed(2)}}%</div>` +
        `<div class="bar-seg" style="width:${{(taxDrag/totPost*100).toFixed(1)}}%;background:#64748B;">Tax Drag ${{taxDrag.toFixed(2)}}%</div>`;
    }}

    ['in-real','in-inf','in-spread','in-corp','in-pers','in-state','in-niit','in-emp'].forEach(id => {{
      document.getElementById(id).addEventListener('input', updateSim);
      document.getElementById(id).addEventListener('change', updateSim);
    }});
    updateSim();
  </script>
</body>
</html>
"""


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    data = load_all_inputs()
    df = data["df"]
    curve = data["curve"]
    coefs = data["coefs"]
    rob = data["rob"]

    figs = {
        "variance": ("00_variance_decomposition.html", fig_variance_decomposition(df)),
        "chart1": ("01_ytm_decomposition.html", fig_ytm_decomposition(df, rating="baa")),
        "chart2": ("02_inflation_vs_ytm.html", fig_inflation_vs_ytm(df, rating="baa")),
        "chart3": ("03_spreads_and_tax_events.html", fig_spreads_and_tax_events(df, date_type="effective")),
        "chart4": ("04_yield_curves_by_inflation.html", fig_yield_curves_by_inflation(curve, regime_col="expinf_regime")),
        "chart5": ("05_regression_coefficients.html", fig_regression_coefficients(coefs, rob)),
    }

    chart_divs: dict[str, str] = {}
    for key, (fname, fig) in figs.items():
        out_path = CHARTS_DIR / fname
        fig.write_html(out_path, include_plotlyjs="cdn")
        chart_divs[key] = fig.to_html(full_html=False, include_plotlyjs=False, config={"responsive": True})
        print(f"  Exported {out_path}")

    sample_span = f"{df.index.min().strftime('%b %Y')} – {df.index.max().strftime('%b %Y')}"
    report_html = build_report_html(chart_divs, sample_span=sample_span, n_months=len(df))
    report_path = OUT_DIR / "report.html"
    report_path.write_text(report_html, encoding="utf-8")
    print(f"\nStandalone interactive report exported to {report_path}")


if __name__ == "__main__":
    main()
