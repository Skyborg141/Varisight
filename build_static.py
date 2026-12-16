"""Build a static HTML version of the Varisight dashboard into ./site for Vercel (or any static host).

    python build_static.py                                   # default portfolio
    python build_static.py --tickers AAPL MSFT NVDA --benchmark QQQ --years 3
    python build_static.py --simulate                         # offline demo data
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
from pathlib import Path

import matplotlib.pyplot as plt

from portfolio import pipeline
from portfolio.data import load_prices, simulated_prices

OUT = Path(__file__).parent / "site"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tickers", nargs="+", default=["AAPL", "MSFT", "NVDA", "JPM", "XOM", "JNJ"])
    ap.add_argument("--weights", nargs="+", type=float, default=None)
    ap.add_argument("--benchmark", default="SPY")
    ap.add_argument("--years", type=float, default=5)
    ap.add_argument("--rf", type=float, default=0.04, help="annual risk-free rate, e.g. 0.04")
    ap.add_argument("--simulate", action="store_true", help="use synthetic prices (no network)")
    ap.add_argument("--app-url", default="", help="link to the live Streamlit app")
    a = ap.parse_args()

    tickers = [t.upper() for t in a.tickers][:8]
    end = dt.date.today()
    start = end - dt.timedelta(days=int(365 * a.years))
    symbols = tickers + ([a.benchmark] if a.benchmark and a.benchmark not in tickers else [])

    simulated = a.simulate
    if not simulated:
        try:
            prices, failed = load_prices(symbols, str(start), str(end))
        except Exception as exc:
            print(f"Download failed: {exc}")
            prices, failed = None, symbols
        if prices is None or prices.empty:
            print("No data from Yahoo Finance - falling back to SIMULATED prices.")
            simulated = True
        elif failed:
            print(f"Skipped (no data): {failed}")
    if simulated:
        prices = simulated_prices(symbols, str(start), str(end))

    res = pipeline.run(prices, tickers, a.weights, a.benchmark, a.rf)

    for mode in ("light", "dark"):  # one chart set per appearance
        (OUT / "charts" / mode).mkdir(parents=True, exist_ok=True)
        for name, fig in pipeline.figures(res, simulated=simulated, theme=mode).items():
            fig.savefig(OUT / "charts" / mode / f"{name}.png", dpi=150, bbox_inches="tight")
            plt.close(fig)

    p = res.stats.loc["Portfolio"]
    kpis = [("Total return", f"{p['Total return']:.1%}"), ("CAGR", f"{p['CAGR']:.1%}"),
            ("Volatility", f"{p['Volatility']:.1%}"), ("Sharpe", f"{p['Sharpe']:.2f}"),
            ("Max drawdown", f"{p['Max drawdown']:.1%}"),
            ("Beta", "-" if "Beta" not in p or p["Beta"] != p["Beta"] else f"{p['Beta']:.2f}")]
    table = pipeline.display_table(res.stats).to_html(classes="stats", border=0, escape=True)
    weights = " · ".join(f"{t} {w:.0%}" for t, w in res.weights.items())

    banner = ('<div class="warn">⚠️ SIMULATED DATA - these are synthetic prices for a demo, '
              'not real market data.</div>') if simulated else ""
    app_link = f'<a class="btn" href="{html.escape(a.app_url)}">Open the interactive app →</a>' if a.app_url else ""

    page = TEMPLATE.format(
        banner=banner, app_link=app_link,
        subtitle=html.escape(
            f"{len(res.assets)} assets · {res.prices.index[0]:%d %b %Y} – {res.prices.index[-1]:%d %b %Y} · "
            f"daily rebalanced · benchmark {a.benchmark} · risk-free {a.rf:.1%}"),
        weights=html.escape(weights),
        kpis="".join(f'<div class="kpi"><span>{k}</span><b>{v}</b></div>' for k, v in kpis),
        table=table,
        built=dt.datetime.now(dt.timezone.utc).strftime("%d %b %Y %H:%M UTC"),
    )
    (OUT / "index.html").write_text(page, encoding="utf-8")
    print(f"Built {OUT / 'index.html'}{'  (SIMULATED DATA)' if simulated else ''}")


TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Varisight · Portfolio risk &amp; return</title>
<meta name="description" content="Returns, volatility, correlations, drawdowns and risk vs return for a stock portfolio - pandas, NumPy, Matplotlib.">
<style>
  :root, [data-theme="light"] {{ color-scheme:light; --ink:#191919; --muted:#666; --line:#e8e8e8; --bg:#f6f6f4; --card:#fff; --hover:#f0f0ee;
    --warn:#8a1c1c; --warn-bg:#fdecec; --warn-line:#f3b4b4; }}
  [data-theme="dark"] {{ color-scheme:dark; --ink:#efefef; --muted:#9c9c9c; --line:#333; --bg:#111111; --card:#191919; --hover:#262626;
    --warn:#f5a3a3; --warn-bg:rgba(235,98,99,.12); --warn-line:rgba(235,98,99,.35); }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; font:15px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif; color:var(--ink); background:var(--bg); }}
  main {{ max-width:1120px; margin:0 auto; padding:40px 20px 64px; }}
  header {{ display:flex; justify-content:space-between; align-items:flex-start; gap:16px; flex-wrap:wrap; }}
  h1 {{ font-size:30px; margin:0 0 4px; letter-spacing:-.01em; }}
  h2 {{ font-size:18px; margin:40px 0 12px; }}
  .sub {{ color:var(--muted); margin:0 0 6px; }}
  .btn {{ display:inline-block; margin-top:12px; padding:8px 14px; border-radius:8px; background:var(--ink); color:var(--card); text-decoration:none; font-weight:600; }}
  .seg {{ display:inline-flex; border:1px solid var(--line); border-radius:9px; overflow:hidden; background:var(--card); }}
  .seg button {{ font:inherit; font-size:14px; padding:6px 14px; border:0; background:transparent; color:var(--muted); cursor:pointer; }}
  .seg button[aria-pressed="true"] {{ background:var(--ink); color:var(--card); font-weight:600; }}
  .seg button:focus-visible {{ outline:2px solid #257de0; outline-offset:-2px; }}
  .warn {{ background:var(--warn-bg); border:1px solid var(--warn-line); color:var(--warn); padding:10px 14px; border-radius:8px; margin:16px 0; font-weight:600; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:12px; margin:24px 0 8px; }}
  .kpi {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:14px 16px; }}
  .kpi span {{ display:block; color:var(--muted); font-size:13px; }}
  .kpi b {{ font-size:26px; font-variant-numeric:tabular-nums; }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px; margin-bottom:16px; }}
  .card img {{ width:100%; height:auto; display:block; }}
  .two {{ display:grid; grid-template-columns:1.25fr 1fr; gap:16px; }}
  @media (max-width:820px) {{ .two {{ grid-template-columns:1fr; }} }}
  .scroll {{ overflow-x:auto; }}
  table.stats {{ border-collapse:collapse; width:100%; font-variant-numeric:tabular-nums; font-size:14px; }}
  table.stats th, table.stats td {{ padding:8px 10px; text-align:right; border-bottom:1px solid var(--line); white-space:nowrap; }}
  table.stats thead th {{ color:var(--muted); font-weight:600; }}
  table.stats tbody th {{ text-align:left; }}
  table.stats tbody tr:first-child {{ font-weight:700; }}
  table.stats tbody tr:hover {{ background:var(--hover); }}
  footer {{ color:var(--muted); font-size:13px; margin-top:40px; }}
</style></head>
<body><main>
  <header>
    <div>
      <h1>📈 Varisight</h1>
      <p class="sub"><b>Insight into your portfolio&#39;s risk and return.</b></p>
      <p class="sub">{subtitle}</p>
      <p class="sub">Weights: {weights}</p>
      {app_link}
    </div>
    <div class="seg" role="group" aria-label="Appearance">
      <button type="button" data-mode="light" aria-pressed="true">☀ Light</button>
      <button type="button" data-mode="dark" aria-pressed="false">☾ Dark</button>
    </div>
  </header>
  {banner}
  <div class="kpis">{kpis}</div>

  <h2>Performance</h2>
  <div class="card"><img src="charts/light/growth.png" data-chart="growth" alt="Growth of $1 for each holding, the portfolio and the benchmark"></div>
  <div class="card"><img src="charts/light/monthly.png" data-chart="monthly" alt="Heatmap of portfolio monthly returns"></div>

  <h2>Risk</h2>
  <div class="two">
    <div class="card"><img src="charts/light/risk_return.png" data-chart="risk_return" alt="Scatter of annualised volatility against annualised return"></div>
    <div class="card"><img src="charts/light/correlation.png" data-chart="correlation" alt="Correlation matrix of daily returns"></div>
  </div>
  <div class="card"><img src="charts/light/drawdown.png" data-chart="drawdown" alt="Portfolio drawdown from peak over time"></div>
  <div class="card"><img src="charts/light/rolling_vol.png" data-chart="rolling_vol" alt="Rolling annualised volatility"></div>

  <h2>Metrics by asset</h2>
  <div class="card scroll">{table}</div>

  <footer>Built {built} with pandas, NumPy and Matplotlib · prices from Yahoo Finance (yfinance) · for education, not investment advice.</footer>
</main>
<script>
  (function () {{
    var root = document.documentElement;
    function apply(mode) {{
      root.setAttribute("data-theme", mode);
      document.querySelectorAll("img[data-chart]").forEach(function (img) {{
        img.src = "charts/" + mode + "/" + img.dataset.chart + ".png";
      }});
      document.querySelectorAll(".seg button").forEach(function (b) {{
        b.setAttribute("aria-pressed", String(b.dataset.mode === mode));
      }});
    }}
    var saved = null;
    try {{ saved = localStorage.getItem("appearance"); }} catch (e) {{}}
    var prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
    apply(saved || (prefersDark ? "dark" : "light"));
    document.querySelectorAll(".seg button").forEach(function (b) {{
      b.addEventListener("click", function () {{
        apply(b.dataset.mode);
        try {{ localStorage.setItem("appearance", b.dataset.mode); }} catch (e) {{}}
      }});
    }});
  }})();
</script>
</body></html>
"""

if __name__ == "__main__":
    main()
