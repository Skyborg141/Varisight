"""Matplotlib figures. Every function returns a Figure, so the same chart works
in Streamlit (st.pyplot) and in the static Vercel export (fig.savefig)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

# Colour-blind-checked categorical order (fixed: colour follows the ticker, never its rank).
# Each mode has its own validated steps - dark is not an automatic inversion of light.
THEMES = {
    "light": {
        "series": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
        "surface": "#ffffff", "ink": "#191919", "muted": "#8c8c8c", "text_2": "#666666",
        "grid": "#e8e8e8", "alert": "#b8292a", "dd_alpha": 0.14,
        "diverging": ["#0f4a96", "#519ced", "#efefef", "#f08a8a", "#b8292a"],
    },
    "dark": {
        "series": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
        "surface": "#191919", "ink": "#efefef", "muted": "#8f8f8f", "text_2": "#9c9c9c",
        "grid": "#333333", "alert": "#eb6263", "dd_alpha": 0.18,
        "diverging": ["#4f9ff5", "#1d5aa6", "#383838", "#a33536", "#f07273"],
    },
}

T: dict = {}
SERIES = INK = MUTED = TEXT_2 = GRID = SURFACE = None
DIVERGING = None


def set_theme(mode: str = "light") -> None:
    """Switch every chart drawn after this call to the 'light' or 'dark' palette."""
    global T, SERIES, INK, MUTED, TEXT_2, GRID, SURFACE, DIVERGING
    T = THEMES[mode]
    SERIES, INK, MUTED, TEXT_2, GRID, SURFACE = (
        T["series"], T["ink"], T["muted"], T["text_2"], T["grid"], T["surface"])
    DIVERGING = LinearSegmentedColormap.from_list("div", T["diverging"])
    plt.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": TEXT_2,
        "axes.titlecolor": INK,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 12,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": TEXT_2,
        "ytick.color": TEXT_2,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "legend.labelcolor": INK,
        "text.color": INK,
        "font.family": "DejaVu Sans",
    })


def cell_text(value: float, limit: float) -> str:
    """Readable label colour for a heatmap cell."""
    if T is THEMES["dark"]:
        return "#ffffff"
    return "#ffffff" if abs(value) > limit * 0.6 else INK


set_theme("light")


def color_map(tickers: list[str]) -> dict[str, str]:
    return {t: SERIES[i % len(SERIES)] for i, t in enumerate(tickers)}


def _pct(ax, axis="y", decimals=0):
    fmt = mtick.PercentFormatter(1.0, decimals=decimals)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def _legend_top(ax, ncol):
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=ncol,
              handlelength=1.6, columnspacing=1.2, borderaxespad=0.2)


def growth_chart(asset_growth: pd.DataFrame, port_growth: pd.Series,
                 bench_growth: pd.Series | None, colors: dict[str, str]):
    fig, ax = plt.subplots(figsize=(10, 4.4))
    for t in asset_growth.columns:
        ax.plot(asset_growth.index, asset_growth[t], lw=1.4, color=colors[t], label=t, alpha=0.9)
    if bench_growth is not None:
        ax.plot(bench_growth.index, bench_growth, lw=1.8, color=MUTED, ls="--", label=bench_growth.name)
    ax.plot(port_growth.index, port_growth, lw=2.6, color=INK, label="Portfolio")
    ax.axhline(1, color=TEXT_2, lw=0.8)
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f"${v:,.2f}"))
    ax.set_title("Growth of $1", pad=30)
    _legend_top(ax, ncol=min(len(asset_growth.columns) + 2, 10))
    fig.tight_layout()
    return fig


def drawdown_chart(port_dd: pd.Series, bench_dd: pd.Series | None):
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.fill_between(port_dd.index, port_dd, 0, color=INK, alpha=T["dd_alpha"], lw=0)
    ax.plot(port_dd.index, port_dd, color=INK, lw=1.6, label="Portfolio")
    if bench_dd is not None:
        ax.plot(bench_dd.index, bench_dd, color=MUTED, lw=1.4, ls="--", label=bench_dd.name)
    trough = port_dd.idxmin()
    ax.scatter([trough], [port_dd.min()], s=40, color=INK, zorder=5,
               edgecolor=SURFACE, linewidth=1.5)
    ax.annotate(f"Max drawdown {port_dd.min():.1%}\n{trough:%d %b %Y}",
                xy=(trough, port_dd.min()), xytext=(10, -4), textcoords="offset points",
                fontsize=9, color=INK, va="top")
    ax.axhline(0, color=TEXT_2, lw=0.8)
    _pct(ax)
    ax.set_ylim(port_dd.min() * 1.25 if bench_dd is None else min(port_dd.min(), bench_dd.min()) * 1.25, 0.02)
    ax.set_title("Drawdown from peak", pad=30)
    _legend_top(ax, ncol=2)
    fig.tight_layout()
    return fig


def correlation_heatmap(corr: pd.DataFrame):
    k = len(corr)
    size = max(4.2, 0.62 * k + 2)
    fig, ax = plt.subplots(figsize=(size + 1, size))
    im = ax.imshow(corr.values, cmap=DIVERGING, vmin=-1, vmax=1)
    ax.set_xticks(range(k), corr.columns, rotation=45, ha="right")
    ax.set_yticks(range(k), corr.index)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-.5, k, 1), minor=True)
    ax.set_yticks(np.arange(-.5, k, 1), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2)
    ax.tick_params(which="both", length=0)
    for i in range(k):
        for j in range(k):
            v = corr.values[i, j]
            ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=9,
                    color=cell_text(v, 1.0))
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.03)
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8, colors=TEXT_2, length=0)
    ax.set_title("Correlation of daily returns")
    fig.tight_layout()
    return fig


def risk_return_scatter(stats: pd.DataFrame, assets: list[str], colors: dict[str, str],
                        bench_label: str | None):
    fig, ax = plt.subplots(figsize=(10, 4.8))
    ax.grid(True, axis="both")

    def point(name, color, size, label):
        x, y = stats.loc[name, "Volatility"], stats.loc[name, "CAGR"]
        ax.scatter(x, y, s=size, color=color, edgecolor=SURFACE, linewidth=2, zorder=4)
        ax.annotate(label, (x, y), xytext=(8, 6), textcoords="offset points",
                    fontsize=9.5, color=INK, weight="bold" if label == "Portfolio" else "normal")

    for t in assets:
        point(t, colors[t], 90, t)
    if bench_label:
        point(bench_label, MUTED, 90, bench_label.replace(" (benchmark)", ""))
    point("Portfolio", INK, 170, "Portfolio")

    ax.axhline(0, color=TEXT_2, lw=0.8)
    _pct(ax, "x")
    _pct(ax, "y")
    ax.set_xlabel("Annualised volatility (risk)")
    ax.set_ylabel("Annualised return (CAGR)")
    ax.set_xlim(left=0)
    ax.set_title("Risk vs return")
    fig.tight_layout()
    return fig


def rolling_vol_chart(port_vol: pd.Series, bench_vol: pd.Series | None, window: int):
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.plot(port_vol.index, port_vol, color=INK, lw=2, label="Portfolio")
    if bench_vol is not None:
        ax.plot(bench_vol.index, bench_vol, color=MUTED, lw=1.5, ls="--", label=bench_vol.name)
    _pct(ax)
    ax.set_ylim(bottom=0)
    ax.set_title(f"Rolling {window}-day volatility (annualised)", pad=30)
    _legend_top(ax, ncol=2)
    fig.tight_layout()
    return fig


def monthly_returns_heatmap(port_returns: pd.Series):
    monthly = (1 + port_returns).resample("ME").prod() - 1
    table = monthly.to_frame("r")
    table["Year"], table["Month"] = table.index.year, table.index.month
    grid = table.pivot(index="Year", columns="Month", values="r").reindex(columns=range(1, 13))
    lim = max(0.05, np.nanmax(np.abs(grid.values)))

    fig, ax = plt.subplots(figsize=(10, 0.55 * len(grid) + 1.4))
    ax.imshow(grid.values, cmap=DIVERGING.reversed(), vmin=-lim, vmax=lim, aspect="auto")
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    ax.set_xticks(range(12), months)
    ax.set_yticks(range(len(grid)), grid.index)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks(np.arange(-.5, 12, 1), minor=True)
    ax.set_yticks(np.arange(-.5, len(grid), 1), minor=True)
    ax.grid(which="minor", color=SURFACE, linewidth=2)
    ax.tick_params(which="both", length=0)
    for i in range(grid.shape[0]):
        for j in range(12):
            v = grid.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:+.1%}", ha="center", va="center", fontsize=8.5,
                        color=cell_text(v, lim))
    ax.set_title("Portfolio monthly returns  (blue = gain, red = loss)")
    fig.tight_layout()
    return fig
