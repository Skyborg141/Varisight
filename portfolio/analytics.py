"""Portfolio analytics in plain pandas / NumPy."""
from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def daily_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return prices.pct_change().dropna(how="all")


def portfolio_returns(prices: pd.DataFrame, weights: np.ndarray, rebalance: str = "daily") -> pd.Series:
    """Portfolio daily returns.

    rebalance="daily"   -> constant weights every day
    rebalance="none"    -> buy & hold: weights drift with prices
    """
    w = np.asarray(weights, dtype=float)
    w = w / w.sum()
    if rebalance == "daily":
        r = daily_returns(prices) @ w
    else:
        value = (prices / prices.iloc[0]) @ w
        r = value.pct_change().dropna()
    r.name = "Portfolio"
    return r


def growth(returns: pd.DataFrame | pd.Series, start: float = 1.0):
    """Growth of `start` invested on day one."""
    return start * (1 + returns).cumprod()


def drawdown(returns: pd.DataFrame | pd.Series):
    """Percent below the running peak (0 at a new high, negative otherwise)."""
    wealth = growth(returns)
    return wealth / wealth.cummax() - 1


def rolling_volatility(returns, window: int = 63):
    return returns.rolling(window).std() * np.sqrt(TRADING_DAYS)


def _stats(r: pd.Series, rf: float, bench: pd.Series | None) -> dict:
    r = r.dropna()
    n = len(r)
    total = (1 + r).prod() - 1
    years = n / TRADING_DAYS
    cagr = (1 + total) ** (1 / years) - 1 if years > 0 else np.nan
    vol = r.std() * np.sqrt(TRADING_DAYS)

    rf_d = (1 + rf) ** (1 / TRADING_DAYS) - 1
    excess = r - rf_d
    sharpe = excess.mean() / r.std() * np.sqrt(TRADING_DAYS) if r.std() > 0 else np.nan
    downside = np.sqrt((np.minimum(excess, 0) ** 2).mean()) * np.sqrt(TRADING_DAYS)
    sortino = excess.mean() * TRADING_DAYS / downside if downside > 0 else np.nan

    dd = drawdown(r)
    mdd = dd.min()
    trough = dd.idxmin()
    peak = growth(r).loc[:trough].idxmax()

    out = {
        "Total return": total,
        "CAGR": cagr,
        "Volatility": vol,
        "Sharpe": sharpe,
        "Sortino": sortino,
        "Max drawdown": mdd,
        "Calmar": cagr / abs(mdd) if mdd < 0 else np.nan,
        "VaR 95% (1d)": -np.quantile(r, 0.05),
        "Best day": r.max(),
        "Worst day": r.min(),
        "MDD peak": peak,
        "MDD trough": trough,
    }
    if bench is not None:
        aligned = pd.concat([r, bench], axis=1, join="inner").dropna()
        cov = np.cov(aligned.iloc[:, 0], aligned.iloc[:, 1])
        out["Beta"] = cov[0, 1] / cov[1, 1] if cov[1, 1] > 0 else np.nan
    return out


def summary_table(asset_returns: pd.DataFrame, port: pd.Series, rf: float = 0.0,
                  bench: pd.Series | None = None) -> pd.DataFrame:
    """One row per asset plus the portfolio (and benchmark, if given)."""
    rows = {"Portfolio": _stats(port, rf, bench)}
    for col in asset_returns.columns:
        rows[col] = _stats(asset_returns[col], rf, bench)
    if bench is not None:
        rows[f"{bench.name} (benchmark)"] = _stats(bench, rf, bench)
    return pd.DataFrame(rows).T


def correlation(asset_returns: pd.DataFrame) -> pd.DataFrame:
    return asset_returns.corr()
