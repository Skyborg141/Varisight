"""One function that turns prices into everything the dashboard shows.
Shared by the Streamlit app and the static (Vercel) build."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import analytics as an


@dataclass
class Result:
    prices: pd.DataFrame
    assets: list[str]
    weights: pd.Series
    asset_returns: pd.DataFrame
    port_returns: pd.Series
    bench_returns: pd.Series | None
    stats: pd.DataFrame
    corr: pd.DataFrame
    bench_label: str | None


def run(prices: pd.DataFrame, assets: list[str], weights: list[float] | None = None,
        benchmark: str | None = None, rf: float = 0.0, rebalance: str = "daily") -> Result:
    assets = [a for a in assets if a in prices.columns]
    w = np.ones(len(assets)) if not weights else np.asarray(weights, dtype=float)
    w = w / w.sum()

    asset_prices = prices[assets]
    asset_returns = an.daily_returns(asset_prices)
    port = an.portfolio_returns(asset_prices, w, rebalance)

    bench = None
    if benchmark and benchmark in prices.columns:
        bench = an.daily_returns(prices[[benchmark]])[benchmark].rename(benchmark)

    stats = an.summary_table(asset_returns, port, rf, bench)
    return Result(
        prices=prices, assets=assets, weights=pd.Series(w, index=assets, name="Weight"),
        asset_returns=asset_returns, port_returns=port, bench_returns=bench,
        stats=stats, corr=an.correlation(asset_returns),
        bench_label=f"{benchmark} (benchmark)" if bench is not None else None,
    )


def figures(res: Result, window: int = 63, simulated: bool = False, theme: str = "light") -> dict:
    from . import charts as ch

    ch.set_theme(theme)

    colors = ch.color_map(res.assets)
    b = res.bench_returns
    figs = {
        "growth": ch.growth_chart(an.growth(res.asset_returns), an.growth(res.port_returns),
                                  an.growth(b) if b is not None else None, colors),
        "drawdown": ch.drawdown_chart(an.drawdown(res.port_returns),
                                      an.drawdown(b) if b is not None else None),
        "risk_return": ch.risk_return_scatter(res.stats, res.assets, colors, res.bench_label),
        "correlation": ch.correlation_heatmap(res.corr),
        "rolling_vol": ch.rolling_vol_chart(an.rolling_volatility(res.port_returns, window),
                                            an.rolling_volatility(b, window) if b is not None else None,
                                            window),
        "monthly": ch.monthly_returns_heatmap(res.port_returns),
    }
    if simulated:  # the label travels with every exported image
        for f in figs.values():
            f.text(0.99, 0.985, "SIMULATED DATA - not real prices", ha="right", va="top",
                   fontsize=9, color=ch.T["alert"], weight="bold")
    return figs


PCT_COLS = ["Total return", "CAGR", "Volatility", "Max drawdown", "VaR 95% (1d)", "Best day", "Worst day"]
RATIO_COLS = ["Sharpe", "Sortino", "Calmar", "Beta"]


def display_table(stats: pd.DataFrame) -> pd.DataFrame:
    """Formatted copy of the stats table for display."""
    cols = [c for c in PCT_COLS[:4] + RATIO_COLS + PCT_COLS[4:] if c in stats.columns]
    out = stats[cols].copy()
    for c in cols:
        out[c] = out[c].map(lambda v: "-" if pd.isna(v) else (f"{v:.1%}" if c in PCT_COLS else f"{v:.2f}"))
    return out
