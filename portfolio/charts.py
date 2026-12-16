"""Interactive Plotly figures: hover tooltips, zoom, clickable legends, range buttons.
Each function returns a plotly Figure, drawn in the active light/dark theme."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

# Colour-blind-checked categorical order (fixed: colour follows the ticker, never its rank).
# Each mode has its own validated steps - dark is not an automatic inversion of light.
THEMES = {
    "light": {
        "series": ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
        "surface": "#ffffff", "ink": "#191919", "muted": "#8c8c8c", "text_2": "#666666",
        "grid": "#e8e8e8", "alert": "#b8292a", "fill": "rgba(25,25,25,0.12)", "button": "#f0f0ee",
        "diverging": ["#0f4a96", "#519ced", "#efefef", "#f08a8a", "#b8292a"],
    },
    "dark": {
        "series": ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"],
        "surface": "#191919", "ink": "#efefef", "muted": "#8f8f8f", "text_2": "#9c9c9c",
        "grid": "#333333", "alert": "#eb6263", "fill": "rgba(239,239,239,0.14)", "button": "#2a2a2a",
        "diverging": ["#4f9ff5", "#1d5aa6", "#383838", "#a33536", "#f07273"],
    },
}
FONT = "Source Sans Pro, Segoe UI, system-ui, sans-serif"
T: dict = THEMES["light"]


def set_theme(mode: str = "light") -> None:
    global T
    T = THEMES[mode]


def color_map(tickers: list[str]) -> dict[str, str]:
    return {t: T["series"][i % len(T["series"])] for i, t in enumerate(tickers)}


def _colorscale(colors: list[str]):
    return [[i / (len(colors) - 1), c] for i, c in enumerate(colors)]


def _style(fig: go.Figure, title: str, height: int, legend: bool = True,
           hovermode: str = "x unified") -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor=T["surface"], plot_bgcolor=T["surface"],
        font=dict(family=FONT, color=T["ink"], size=13),
        title=dict(text=f"<b>{title}</b>", x=0, xanchor="left", y=0.98, yanchor="top",
                   font=dict(size=17, color=T["ink"])),
        margin=dict(l=10, r=10, t=88 if legend else 56, b=10),
        hovermode=hovermode,
        hoverlabel=dict(bgcolor=T["surface"], bordercolor=T["grid"],
                        font=dict(color=T["ink"], family=FONT, size=13)),
        legend=dict(orientation="h", x=0, xanchor="left", y=1.0, yanchor="bottom",
                    bgcolor="rgba(0,0,0,0)", font=dict(color=T["ink"]),
                    itemclick="toggle", itemdoubleclick="toggleothers"),
        showlegend=legend,
        dragmode="zoom",
    )
    fig.update_xaxes(showgrid=False, linecolor=T["grid"], tickfont=dict(color=T["text_2"]),
                     zeroline=False, automargin=True, showspikes=True, spikecolor=T["muted"], spikethickness=1,
                     spikedash="dot", spikemode="across")
    fig.update_yaxes(gridcolor=T["grid"], linecolor=T["grid"], tickfont=dict(color=T["text_2"]),
                     zeroline=False, automargin=True, title_font=dict(color=T["text_2"]))
    return fig


def _range_buttons(fig: go.Figure) -> None:
    fig.update_xaxes(rangeselector=dict(
        buttons=[dict(count=1, label="1M", step="month", stepmode="backward"),
                 dict(count=6, label="6M", step="month", stepmode="backward"),
                 dict(count=1, label="YTD", step="year", stepmode="todate"),
                 dict(count=1, label="1Y", step="year", stepmode="backward"),
                 dict(count=3, label="3Y", step="year", stepmode="backward"),
                 dict(step="all", label="All")],
        x=1, xanchor="right", y=1.0, yanchor="bottom",
        bgcolor=T["button"], activecolor=T["series"][0],
        font=dict(color=T["ink"], size=12), bordercolor=T["grid"], borderwidth=1,
    ))


def watermark(fig: go.Figure, text: str) -> None:
    """Append a warning to the chart title (kept clear of the toolbar)."""
    title = fig.layout.title.text or ""
    fig.update_layout(title_text=f'{title}   <span style="font-size:12px;color:{T["alert"]}"><b>{text}</b></span>')


# ---------------------------------------------------------------- charts
def growth_chart(asset_growth: pd.DataFrame, port_growth: pd.Series,
                 bench_growth: pd.Series | None, colors: dict[str, str]) -> go.Figure:
    fig = go.Figure()
    for t in asset_growth.columns:
        fig.add_scatter(x=asset_growth.index, y=asset_growth[t], name=t, mode="lines",
                        line=dict(color=colors[t], width=1.6),
                        hovertemplate="%{y:$,.2f}")
    if bench_growth is not None:
        fig.add_scatter(x=bench_growth.index, y=bench_growth, name=str(bench_growth.name), mode="lines",
                        line=dict(color=T["muted"], width=2, dash="dash"), hovertemplate="%{y:$,.2f}")
    fig.add_scatter(x=port_growth.index, y=port_growth, name="Portfolio", mode="lines",
                    line=dict(color=T["ink"], width=3.2), hovertemplate="<b>%{y:$,.2f}</b>")
    fig.add_hline(y=1, line=dict(color=T["text_2"], width=1))
    _style(fig, "Growth of $1", 500)
    fig.update_yaxes(tickprefix="$", tickformat=",.2f")
    fig.update_xaxes(hoverformat="%d %b %Y")
    _range_buttons(fig)
    return fig


def drawdown_chart(port_dd: pd.Series, bench_dd: pd.Series | None) -> go.Figure:
    fig = go.Figure()
    if bench_dd is not None:
        fig.add_scatter(x=bench_dd.index, y=bench_dd, name=str(bench_dd.name), mode="lines",
                        line=dict(color=T["muted"], width=1.6, dash="dash"), hovertemplate="%{y:.1%}")
    fig.add_scatter(x=port_dd.index, y=port_dd, name="Portfolio", mode="lines", fill="tozeroy",
                    fillcolor=T["fill"], line=dict(color=T["ink"], width=1.8),
                    hovertemplate="<b>%{y:.1%}</b>")
    trough = port_dd.idxmin()
    fig.add_scatter(x=[trough], y=[port_dd.min()], mode="markers", showlegend=False, hoverinfo="skip",
                    marker=dict(size=11, color=T["ink"], line=dict(color=T["surface"], width=2)))
    fig.add_annotation(x=trough, y=port_dd.min(), text=f"Max drawdown {port_dd.min():.1%}<br>{trough:%d %b %Y}",
                       showarrow=False, xanchor="left", yanchor="top", xshift=10,
                       font=dict(color=T["ink"], size=12), align="left")
    _style(fig, "Drawdown from peak", 380)
    fig.update_yaxes(tickformat=".0%")
    fig.update_xaxes(hoverformat="%d %b %Y")
    _range_buttons(fig)
    return fig


def rolling_vol_chart(port_vol: pd.Series, bench_vol: pd.Series | None, window: int) -> go.Figure:
    fig = go.Figure()
    if bench_vol is not None:
        fig.add_scatter(x=bench_vol.index, y=bench_vol, name=str(bench_vol.name), mode="lines",
                        line=dict(color=T["muted"], width=1.6, dash="dash"), hovertemplate="%{y:.1%}")
    fig.add_scatter(x=port_vol.index, y=port_vol, name="Portfolio", mode="lines",
                    line=dict(color=T["ink"], width=2.2), hovertemplate="<b>%{y:.1%}</b>")
    _style(fig, f"Rolling {window}-day volatility (annualised)", 360)
    fig.update_yaxes(tickformat=".0%", rangemode="tozero")
    fig.update_xaxes(hoverformat="%d %b %Y")
    _range_buttons(fig)
    return fig


def risk_return_scatter(stats: pd.DataFrame, assets: list[str], colors: dict[str, str],
                        bench_label: str | None) -> go.Figure:
    fig = go.Figure()

    def point(name, color, size, label, bold=False):
        r = stats.loc[name]
        fig.add_scatter(
            x=[r["Volatility"]], y=[r["CAGR"]], name=label, mode="markers+text",
            text=[f"<b>{label}</b>" if bold else label], textposition="top right",
            textfont=dict(color=T["ink"], size=13),
            marker=dict(size=size, color=color, line=dict(color=T["surface"], width=2)),
            customdata=[[r["Sharpe"], r["Max drawdown"]]],
            hovertemplate=(f"<b>{label}</b><br>Return (CAGR) %{{y:.1%}}<br>Volatility %{{x:.1%}}"
                           "<br>Sharpe %{customdata[0]:.2f}<br>Max drawdown %{customdata[1]:.1%}<extra></extra>"),
        )

    for t in assets:
        point(t, colors[t], 15, t)
    if bench_label:
        point(bench_label, T["muted"], 15, bench_label.replace(" (benchmark)", ""))
    point("Portfolio", T["ink"], 22, "Portfolio", bold=True)

    fig.add_hline(y=0, line=dict(color=T["text_2"], width=1))
    _style(fig, "Risk vs return", 480, legend=False, hovermode="closest")
    fig.update_xaxes(title="Annualised volatility (risk)", tickformat=".0%", showgrid=True,
                     gridcolor=T["grid"], rangemode="tozero", showspikes=False)
    fig.update_yaxes(title="Annualised return (CAGR)", tickformat=".0%")
    return fig


def correlation_heatmap(corr: pd.DataFrame) -> go.Figure:
    k = len(corr)
    fig = go.Figure(go.Heatmap(
        z=corr.values, x=list(corr.columns), y=list(corr.index), zmin=-1, zmax=1,
        colorscale=_colorscale(T["diverging"]), xgap=2, ygap=2,
        texttemplate="%{z:.2f}", textfont=dict(size=13),
        hovertemplate="<b>%{y} × %{x}</b><br>Correlation %{z:.2f}<extra></extra>",
        colorbar=dict(thickness=12, outlinewidth=0, tickfont=dict(color=T["text_2"]), len=0.9),
    ))
    _style(fig, "Correlation of daily returns", max(380, 60 * k + 120), legend=False, hovermode="closest")
    fig.update_xaxes(showspikes=False, side="bottom")
    fig.update_yaxes(autorange="reversed", showgrid=False, showspikes=False)
    return fig


def monthly_returns_heatmap(port_returns: pd.Series) -> go.Figure:
    monthly = (1 + port_returns).resample("ME").prod() - 1
    table = monthly.to_frame("r")
    table["Year"], table["Month"] = table.index.year, table.index.month
    grid = table.pivot(index="Year", columns="Month", values="r").reindex(columns=range(1, 13))
    lim = float(max(0.05, np.nanmax(np.abs(grid.values))))
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

    fig = go.Figure(go.Heatmap(
        z=grid.values, x=months, y=[str(y) for y in grid.index], zmin=-lim, zmax=lim, zmid=0,
        colorscale=_colorscale(T["diverging"][::-1]), xgap=2, ygap=2,
        texttemplate="%{z:+.1%}", textfont=dict(size=12), hoverongaps=False,
        hovertemplate="<b>%{x} %{y}</b><br>Return %{z:+.2%}<extra></extra>",
        colorbar=dict(thickness=12, outlinewidth=0, tickformat=".0%", tickfont=dict(color=T["text_2"])),
    ))
    _style(fig, "Portfolio monthly returns  (blue = gain, red = loss)",
           max(260, 46 * len(grid) + 110), legend=False, hovermode="closest")
    fig.update_xaxes(showspikes=False)
    fig.update_yaxes(autorange="reversed", showgrid=False, showspikes=False, type="category")
    return fig
