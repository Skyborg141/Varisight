"""Price loading: yfinance for real data, a seeded simulator as an offline fallback."""
from __future__ import annotations

import numpy as np
import pandas as pd


def load_prices(tickers: list[str], start: str, end: str | None = None) -> tuple[pd.DataFrame, list[str]]:
    """Download adjusted close prices. Returns (prices, failed_tickers)."""
    import yfinance as yf

    tickers = list(dict.fromkeys(t.strip().upper() for t in tickers if t.strip()))
    raw = yf.download(tickers, start=start, end=end, auto_adjust=True,
                      progress=False, group_by="column", threads=True)
    if raw is None or raw.empty:
        return pd.DataFrame(), tickers

    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]]
    if isinstance(close, pd.Series):
        close = close.to_frame()
    if close.shape[1] == 1 and len(tickers) == 1:
        close.columns = tickers

    close = close.dropna(axis=1, how="all")
    failed = [t for t in tickers if t not in close.columns]
    close = close[[t for t in tickers if t in close.columns]]  # keep user order
    close = close.ffill().dropna(how="any")                    # common date range only
    close.index = pd.to_datetime(close.index).tz_localize(None)
    return close, failed


def simulated_prices(tickers: list[str], start: str = "2021-01-01", end: str | None = None,
                     seed: int = 28) -> pd.DataFrame:
    """Correlated geometric Brownian motion. For offline demos only - NOT real prices."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start=start, end=end or pd.Timestamp.today().normalize())
    n, k = len(dates), len(tickers)

    mu = rng.uniform(0.04, 0.22, k) / 252                 # annual drift 4-22%
    vol = rng.uniform(0.18, 0.45, k) / np.sqrt(252)       # annual vol 18-45%
    market = rng.normal(0, 1, n)
    betas = rng.uniform(0.5, 0.9, k)
    idio = rng.normal(0, 1, (n, k))
    z = market[:, None] * betas + idio * np.sqrt(1 - betas ** 2)
    rets = mu - 0.5 * vol ** 2 + vol * z
    prices = 100 * np.exp(np.cumsum(rets, axis=0))
    return pd.DataFrame(prices, index=dates, columns=tickers)
