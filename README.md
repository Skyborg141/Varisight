# 📈 Varisight

**Insight into your portfolio's risk and return.**

Pick a handful of stocks, set the weights, and get the analysis a finance team expects on one page: **returns, volatility, correlations, drawdowns and risk vs return**, measured against a benchmark.

**Live app:** `https://varisight.streamlit.app` · **Static report:** `https://varisight.vercel.app`

<!-- After deploying, take a screenshot and add it here: ![Dashboard](docs/screenshot.png) -->

## Features

| Area | What you get |
|---|---|
| Performance | Growth of $1 for each holding, the portfolio and the benchmark · monthly returns heatmap |
| Risk | Annualised volatility, Sharpe, Sortino, Calmar, 1-day 95% VaR, beta vs benchmark |
| Drawdowns | Underwater chart with the max drawdown and its peak and trough dates |
| Correlation | Daily-return correlation matrix, plus the most and least correlated pairs |
| Risk vs return | Scatter showing where the portfolio sits relative to its holdings |
| Controls | Any Yahoo tickers (up to 8), equal or custom weights, daily rebalancing or buy-and-hold, risk-free rate, rolling window, date range |
| Appearance | Light / Dark switch: charts are redrawn with a separate dark palette (not inverted), and the static page remembers the choice |
| Export | Metrics table, raw prices and a CSV download |

**Stack:** Python · pandas · NumPy · Matplotlib · yfinance · Streamlit

## Project structure

```
portfolio/
  data.py        # yfinance loader (+ seeded simulator for offline demos)
  analytics.py   # returns, CAGR, vol, Sharpe, Sortino, drawdown, VaR, beta (pandas/NumPy)
  charts.py      # Matplotlib figures (colour-blind-checked palette)
  pipeline.py    # prices -> metrics + figures, shared by both front-ends
  appearance.py  # light/dark styling for the Streamlit app
app.py           # Streamlit dashboard (interactive)
build_static.py  # renders the same dashboard to site/index.html (for Vercel)
```

## Run locally

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
streamlit run app.py
```

## Metric definitions

- **Daily returns:** `prices.pct_change()`. **Portfolio:** weighted sum, rebalanced daily, or buy-and-hold where the weights drift with prices.
- **CAGR:** `(1 + total_return) ** (252 / n_days) - 1`
- **Volatility:** `std(daily) * sqrt(252)`
- **Sharpe:** `mean(daily - rf_daily) / std(daily) * sqrt(252)`
- **Sortino:** like Sharpe, but divided by the downside deviation
- **Max drawdown:** `min(wealth / wealth.cummax() - 1)`
- **VaR 95% (1d):** the 5th percentile of daily returns (historical)
- **Beta:** `cov(portfolio, benchmark) / var(benchmark)`

## Deploy

### 1. Streamlit Community Cloud: the interactive app (free)

1. Push this folder to a public GitHub repo, for example `Skyborg141/varisight`.
2. Go to **share.streamlit.io**, sign in with GitHub and click **Create app**.
3. Pick the repo and branch, set the main file to `app.py`, and optionally choose a custom subdomain.
4. Deploy. It installs `requirements.txt` and gives you a `*.streamlit.app` URL.

### 2. Vercel: a static report page

Vercel can't host a Streamlit server, because Streamlit needs a long-running Python process and websockets. Instead, `build_static.py` renders the same charts and metrics into a static `site/` folder, which Vercel serves very fast.

**Quick (one-off):**
```bash
python build_static.py --app-url https://<your-app>.streamlit.app
npx vercel deploy site --prod
```

**Auto-refresh every weekday (GitHub Actions):**
1. Run `npx vercel link` once locally, then open `.vercel/project.json` to find the `orgId` and `projectId`.
2. Create a token at vercel.com → Account Settings → Tokens.
3. In the GitHub repo, go to Settings → Secrets and variables → Actions and add the secrets `VERCEL_TOKEN`, `VERCEL_ORG_ID` and `VERCEL_PROJECT_ID`. Optionally add the variable `STREAMLIT_APP_URL`.
4. The `.github/workflows/deploy-vercel.yml` workflow rebuilds with fresh prices on every push and every weekday, then deploys.

Customise the static portfolio:
```bash
python build_static.py --tickers AAPL MSFT NVDA GOOGL --weights 40 30 20 10 --benchmark QQQ --years 3
```

## Notes

- Prices are Yahoo Finance adjusted closes via `yfinance`. The library is unofficial, so it can be rate-limited from time to time.
- If Yahoo can't be reached, the app falls back to clearly labelled **simulated** prices, so the UI still works offline.
- For education only. This is not investment advice.
