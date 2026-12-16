"""Light / dark appearance for the Streamlit app.

Streamlit can't switch its theme from Python, so the chosen mode is applied with
CSS (page, sidebar, inputs, tabs, metrics) and tables are rendered as HTML that
follows the same colours. Charts are redrawn with the matching Matplotlib palette.
"""
from __future__ import annotations

import pandas as pd

PALETTES = {
    "light": dict(bg="#ffffff", side="#f6f6f4", text="#191919", text2="#666666",
                  line="#e8e8e8", field="#ffffff", hover="#f0f0ee",
                  good="#006c10", good_bg="#e6f4e8", bad="#b8292a", bad_bg="#fdecec",
                  alert="#8a1c1c", alert_bg="#fdecec", alert_line="#f3b4b4"),
    "dark": dict(bg="#191919", side="#222222", text="#efefef", text2="#9c9c9c",
                 line="#333333", field="#2a2a2a", hover="#303030",
                 good="#5fd174", good_bg="rgba(10,172,35,.16)", bad="#f28b8c", bad_bg="rgba(235,98,99,.16)",
                 alert="#f5a3a3", alert_bg="rgba(235,98,99,.12)", alert_line="rgba(235,98,99,.35)"),
}


def css(mode: str) -> str:
    c = PALETTES[mode]
    return f"""
<style>
:root {{ color-scheme: {mode}; }}
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
  background: {c['bg']}; color: {c['text']};
}}
[data-testid="stHeader"] {{ background: {c['bg']}; }}
[data-testid="stToolbar"] *, [data-testid="stHeader"] button {{ color: {c['text']} !important; }}
[data-testid="stSidebar"], [data-testid="stSidebar"] > div {{ background: {c['side']}; }}
[data-testid="stSidebarCollapseButton"] *, [data-testid="stExpandSidebarButton"] * {{ color: {c['text2']} !important; }}

.stApp h1, .stApp h2, .stApp h3, .stApp h4,
[data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] p,
[data-testid="stMarkdownContainer"] li, [data-testid="stMarkdownContainer"] strong,
[data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] p,
[data-baseweb="radio"] div, [data-testid="stMetricValue"], [data-testid="stMetricValue"] div {{
  color: {c['text']};
}}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p,
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p,
[data-testid="stTooltipIcon"] svg {{ color: {c['text2']} !important; }}

/* inputs */
[data-testid="stTextInputRootElement"], [data-testid="stNumberInputContainer"],
[data-testid="stDateInputField"], [data-testid="stDateInputField"] input,
[data-baseweb="input"] input, [data-testid="stNumberInput"] button {{
  background: {c['field']} !important; color: {c['text']} !important;
  -webkit-text-fill-color: {c['text']}; border-color: {c['line']} !important;
}}
[data-testid="stNumberInput"] button svg, [data-testid="stDateInput"] svg {{ color: {c['text2']}; fill: {c['text2']}; }}
[data-testid="stSlider"] [data-testid="stSliderTickBarMin"],
[data-testid="stSlider"] [data-testid="stSliderTickBarMax"] {{ color: {c['text2']}; }}

/* tabs */
button[data-baseweb="tab"] p {{ color: {c['text2']}; }}
button[data-baseweb="tab"][aria-selected="true"] p {{ color: {c['text']}; font-weight: 600; }}
[data-baseweb="tab-border"] {{ background: {c['line']}; }}

/* segmented control */
[data-testid="stButtonGroup"] button[data-variant="segmented_control"]:not([aria-checked="true"]):not([data-selected]) {{
  background: {c['field']}; color: {c['text2']}; border-color: {c['line']};
}}
[data-testid="stButtonGroup"] button [data-testid="stMarkdownContainer"] p {{ color: inherit !important; }}

/* alerts */
[data-testid="stAlertContainer"] {{ background: {c['alert_bg']}; color: {c['alert']};
  border: 1px solid {c['alert_line']}; }}
[data-testid="stAlertContainer"] [data-testid="stMarkdownContainer"] p {{ color: {c['alert']} !important; font-weight: 600; }}

/* KPI cards */
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin: 8px 0 18px; }}
.kpi {{ border: 1px solid {c['line']}; border-radius: 12px; padding: 12px 14px; background: {c['side']}; }}
.kpi .l {{ color: {c['text2']}; font-size: 13px; }}
.kpi .v {{ color: {c['text']}; font-size: 28px; font-weight: 600; line-height: 1.25; font-variant-numeric: tabular-nums; }}
.kpi .d {{ display: inline-block; margin-top: 4px; font-size: 12.5px; padding: 1px 8px; border-radius: 999px;
  color: {c['text2']}; background: {c['field']}; font-variant-numeric: tabular-nums; }}
.kpi .d.good {{ color: {c['good']}; background: {c['good_bg']}; }}
.kpi .d.bad {{ color: {c['bad']}; background: {c['bad_bg']}; }}

/* buttons */
[data-testid="stDownloadButton"] button, [data-testid="stBaseButton-secondary"] {{
  background: {c['field']}; color: {c['text']}; border-color: {c['line']};
}}
[data-testid="stDownloadButton"] button:hover {{ background: {c['hover']}; }}

/* HTML tables */
.pd-wrap {{ overflow: auto; border: 1px solid {c['line']}; border-radius: 10px; margin-bottom: 1rem; }}
.pd-table {{ border-collapse: collapse; width: 100%; font-size: 14px; font-variant-numeric: tabular-nums; }}
.pd-table th, .pd-table td {{ padding: 7px 12px; text-align: right; white-space: nowrap;
  border-bottom: 1px solid {c['line']}; color: {c['text']}; background: {c['bg']}; }}
.pd-table thead th {{ position: sticky; top: 0; z-index: 1; color: {c['text2']}; font-weight: 600; background: {c['side']}; }}
.pd-table tbody th {{ text-align: left; font-weight: 600; }}
.pd-table tbody tr:hover td, .pd-table tbody tr:hover th {{ background: {c['hover']}; }}
.pd-table tr:last-child td, .pd-table tr:last-child th {{ border-bottom: none; }}
</style>
"""


def html_table(df: pd.DataFrame, max_height: int | None = None, index_name: str = "") -> str:
    df = df.copy()
    if isinstance(df.index, pd.DatetimeIndex):
        df.index = df.index.strftime("%Y-%m-%d")
    df.index.name = index_name or None
    table = df.to_html(classes="pd-table", border=0, escape=True)
    style = f' style="max-height:{max_height}px"' if max_height else ""
    return f'<div class="pd-wrap"{style}>{table}</div>'


def kpi_cards(items: list[tuple]) -> str:
    """items: (label, value, delta_text or None, good: True/False/None)."""
    out = []
    for label, value, delta, good in items:
        cls = "" if good is None else ("good" if good else "bad")
        arrow = "" if good is None else ("▲ " if delta and delta.lstrip().startswith("+") else "▼ ")
        d = f'<div class="d {cls}">{arrow}{delta}</div>' if delta else ""
        out.append(f'<div class="kpi"><div class="l">{label}</div><div class="v">{value}</div>{d}</div>')
    return f'<div class="kpis">{"".join(out)}</div>'
