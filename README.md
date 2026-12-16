# 📈 Varisight

**Insight into your portfolio's risk and return.**

Pick a handful of stocks, set the weights, and get the analysis a finance team expects on one page: **returns, volatility, correlations, drawdowns and risk vs return**, measured against a benchmark.

**Live app:** [varisight.streamlit.app](https://varisight.streamlit.app)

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
| Interactivity | Hover tooltips on every chart, zoom and pan, 1M/6M/YTD/1Y/3Y/All range buttons, click a legend item to hide it (double-click to isolate), PNG download per chart |
| Appearance | Light / Dark switch: charts are redrawn with a separate dark palette (not inverted) |
| Export | Metrics table, raw prices and a CSV download |

**Stack:** Python · pandas · NumPy · Plotly · yfinance · Streamlit

## Project structure

```
portfolio/
  data.py        # yfinance loader (+ seeded simulator for offline demos)
  analytics.py   # returns, CAGR, vol, Sharpe, Sortino, drawdown, VaR, beta (pandas/NumPy)
  charts.py      # interactive Plotly charts (colour-blind-checked palette)
  pipeline.py    # prices -> metrics + figures
  appearance.py  # light/dark styling for the Streamlit app
app.py           # Streamlit dashboard (interactive)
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

## Deploy (Streamlit Community Cloud, free)

1. Push this folder to a public GitHub repo.
2. Go to **share.streamlit.io**, sign in with GitHub and click **Create app**.
3. Pick the repo and branch, set the main file to `app.py`, and choose a custom subdomain.
4. Deploy. It installs `requirements.txt` and gives you a `*.streamlit.app` URL.

## Notes

- Prices are Yahoo Finance adjusted closes via `yfinance`. The library is unofficial, so it can be rate-limited from time to time.
- If Yahoo can't be reached, the app falls back to clearly labelled **simulated** prices, so the UI still works offline.
- For education only. This is not investment advice.
