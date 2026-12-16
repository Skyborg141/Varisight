"""Varisight - portfolio risk & return analytics (Streamlit app).

Run locally:   streamlit run app.py
"""
from __future__ import annotations

import datetime as dt

import pandas as pd
import streamlit as st

from portfolio import pipeline
from portfolio.appearance import css, html_table, kpi_cards
from portfolio.data import load_prices, simulated_prices

st.set_page_config(page_title="Varisight · Portfolio risk & return", page_icon="📈", layout="wide")

DEFAULT_TICKERS = "AAPL, MSFT, NVDA, JPM, XOM, JNJ"


@st.cache_data(ttl=60 * 60, show_spinner="Downloading prices from Yahoo Finance…")
def get_prices(tickers: tuple[str, ...], start: str, end: str):
    return load_prices(list(tickers), start, end)


# ---------------- Sidebar ----------------
def default_mode() -> str:
    """Start in whatever theme the viewer's Streamlit is already using."""
    try:
        return "dark" if st.context.theme.type == "dark" else "light"
    except Exception:
        return "light"


with st.sidebar:
    appearance = st.segmented_control(
        "Appearance", ["Light", "Dark"], default=default_mode().title(), key="appearance")
    mode = (appearance or "Light").lower()
    st.markdown(css(mode), unsafe_allow_html=True)

    st.header("Portfolio")
    raw = st.text_input("Tickers (comma-separated)", DEFAULT_TICKERS,
                        help="Any Yahoo Finance symbol: AAPL, TSLA, BRK-B, ^GSPC, BTC-USD…")
    tickers = list(dict.fromkeys(t.strip().upper() for t in raw.split(",") if t.strip()))[:8]
    if len(raw.split(",")) > 8:
        st.caption("Showing the first 8 tickers.")

    benchmark = st.text_input("Benchmark", "SPY").strip().upper() or None

    c1, c2 = st.columns(2)
    start = c1.date_input("Start", dt.date.today() - dt.timedelta(days=365 * 5))
    end = c2.date_input("End", dt.date.today())

    weight_mode = st.radio("Weights", ["Equal", "Custom"], horizontal=True)
    weights = None
    if weight_mode == "Custom" and tickers:
        st.caption("Relative weights - they're normalised to 100%.")
        weights = [st.slider(t, 0, 100, 100 // len(tickers), key=f"w_{t}") for t in tickers]
        if sum(weights) == 0:
            st.warning("All weights are zero - using equal weights.")
            weights = None

    rebalance = st.radio("Rebalancing", ["Daily", "Buy & hold"], horizontal=True,
                         help="Daily keeps weights constant; buy & hold lets winners grow.")
    rf = st.number_input("Risk-free rate (annual %)", 0.0, 20.0, 4.0, 0.25) / 100
    window = st.select_slider("Rolling window (trading days)", [21, 42, 63, 126, 252], 63)

if not tickers:
    st.info("Add at least one ticker in the sidebar.")
    st.stop()
if start >= end:
    st.error("Start date must be before end date.")
    st.stop()

# ---------------- Data ----------------
symbols = tuple(tickers + ([benchmark] if benchmark and benchmark not in tickers else []))
simulated = False
try:
    prices, failed = get_prices(symbols, str(start), str(end))
except Exception as exc:  # network / Yahoo outage
    prices, failed = pd.DataFrame(), list(symbols)
    st.warning(f"Yahoo Finance request failed ({exc.__class__.__name__}).")

if prices.empty or not any(t in prices.columns for t in tickers):
    simulated = True
    prices, failed = simulated_prices(list(symbols), str(start), str(end)), []

if failed:
    st.warning(f"No data for: {', '.join(failed)} - check the symbols.")

res = pipeline.run(prices, tickers, weights, benchmark, rf,
                   "daily" if rebalance == "Daily" else "none")
if len(res.port_returns) < window + 5:
    st.error("Not enough overlapping history for these tickers - widen the date range.")
    st.stop()

# ---------------- Header ----------------
st.title("📈 Varisight")
st.markdown("**Insight into your portfolio's risk and return.**")
st.caption(
    f"{len(res.assets)} assets · {res.prices.index[0]:%d %b %Y} → {res.prices.index[-1]:%d %b %Y} · "
    f"{len(res.port_returns):,} trading days · "
    f"{'daily rebalanced' if rebalance == 'Daily' else 'buy & hold'} · risk-free {rf:.2%}"
)
if simulated:
    st.error("⚠️ SIMULATED DATA - Yahoo Finance was unreachable, so these are synthetic prices, not real ones.")

p = res.stats.loc["Portfolio"]
b = res.stats.loc[res.bench_label] if res.bench_label else None


def delta(metric, higher_is_better=True, pct=True):
    """(text, good?) comparing the portfolio with the benchmark."""
    if b is None or pd.isna(b[metric]):
        return None, None
    d = p[metric] - b[metric]
    text = (f"{d * 100:+.1f} pp" if pct else f"{d:+.2f}") + f" vs {benchmark}"
    return text, (d >= 0) == higher_is_better


def card(label, value, metric=None, **kw):
    text, good = delta(metric, **kw) if metric else (None, None)
    return label, value, text, good


st.markdown(kpi_cards([
    card("Total return", f"{p['Total return']:.1%}", "Total return"),
    card("CAGR", f"{p['CAGR']:.1%}", "CAGR"),
    card("Volatility", f"{p['Volatility']:.1%}", "Volatility", higher_is_better=False),
    card("Sharpe", f"{p['Sharpe']:.2f}", "Sharpe", pct=False),
    card("Max drawdown", f"{p['Max drawdown']:.1%}", "Max drawdown"),
    card("Beta", "-" if pd.isna(p.get("Beta")) else f"{p['Beta']:.2f}"),
]), unsafe_allow_html=True)

figs = pipeline.figures(res, window, simulated, theme=mode)


PLOT_CONFIG = {"displaylogo": False, "scrollZoom": False,
               "modeBarButtonsToRemove": ["lasso2d", "select2d"],
               "toImageButtonOptions": {"format": "png", "scale": 2, "filename": "varisight"}}


def show(fig):
    # theme=None keeps our own light/dark palette instead of Streamlit's
    st.plotly_chart(fig, width="stretch", theme=None, config=PLOT_CONFIG)


# ---------------- Tabs ----------------
t1, t2, t3, t4 = st.tabs(["Performance", "Risk", "Correlation", "Data"])

with t1:
    show(figs["growth"])
    show(figs["monthly"])

with t2:
    show(figs["risk_return"])
    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            "- **Up and to the left** is better: more return per unit of risk.\n"
            "- The **portfolio** usually sits left of its holdings - that's diversification.\n"
            f"- Portfolio Sharpe **{p['Sharpe']:.2f}**, Sortino **{p['Sortino']:.2f}**, "
            f"1-day 95% VaR **{p['VaR 95% (1d)']:.2%}**."
        )
    with c2:
        st.markdown(
            f"Worst peak-to-trough: **{p['Max drawdown']:.1%}** "
            f"({p['MDD peak']:%d %b %Y} → {p['MDD trough']:%d %b %Y})."
        )
    show(figs["drawdown"])
    show(figs["rolling_vol"])

with t3:
    c1, c2 = st.columns([1.2, 1])
    with c1:
        show(figs["correlation"])
    with c2:
        corr = res.corr.where(~pd.DataFrame(
            [[i <= j for j in range(len(res.corr))] for i in range(len(res.corr))],
            index=res.corr.index, columns=res.corr.columns))
        pairs = corr.stack().dropna().sort_values()
        if len(pairs):
            st.subheader("Pairs")
            st.markdown(f"**Most correlated:** {pairs.index[-1][0]} / {pairs.index[-1][1]} ({pairs.iloc[-1]:.2f})")
            st.markdown(f"**Least correlated:** {pairs.index[0][0]} / {pairs.index[0][1]} ({pairs.iloc[0]:.2f})")
            st.markdown(f"**Average pairwise:** {pairs.mean():.2f}")
            st.caption("Lower correlation between holdings → more diversification benefit.")

with t4:
    st.subheader("Metrics by asset")
    st.markdown(html_table(pipeline.display_table(res.stats)), unsafe_allow_html=True)
    st.subheader("Weights")
    st.markdown(html_table(res.weights.map("{:.1%}".format).to_frame().T), unsafe_allow_html=True)
    st.subheader("Prices")
    st.markdown(html_table(res.prices.sort_index(ascending=False).map("{:,.2f}".format),
                           max_height=360, index_name="Date"), unsafe_allow_html=True)
    st.download_button("Download prices (CSV)", res.prices.to_csv().encode(), "prices.csv", "text/csv")

st.caption("Data: Yahoo Finance via yfinance (adjusted close). For education, not investment advice.")
