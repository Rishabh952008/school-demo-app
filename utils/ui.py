"""Shared look and feel: brand header, metric rows, money and date formats, charts, footer."""
from __future__ import annotations

import datetime as dt

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from utils import data

NAVY = "#16294D"
ACCENT = "#B45309"
LIGHT = "#F2F5FA"
GREY = "#94A3B8"
GREEN = "#15803D"
RED = "#B91C1C"
SERIES = [NAVY, ACCENT, "#3B82C4", "#7C8BA6", "#D9A066"]

CSS = f"""
<style>
.block-container {{padding-top: 2.6rem; padding-bottom: 1.5rem; max-width: 900px;}}
.rd-brand {{display:flex; align-items:baseline; gap:.5rem; flex-wrap:wrap;
  border-bottom: 3px solid {ACCENT}; padding-bottom:.35rem; margin-bottom:.6rem;}}
.rd-brand .logo {{font-weight:800; font-size:1.05rem; color:{NAVY}; letter-spacing:-.01em;}}
.rd-brand .logo span {{color:{ACCENT};}}
.rd-brand .tag {{font-size:.8rem; color:#5B6B86;}}
.rd-brand .inst {{margin-left:auto; font-size:.78rem; background:{LIGHT}; color:{NAVY};
  padding:.1rem .5rem; border-radius:999px; white-space:nowrap;}}
h1.rd-title {{font-size:1.45rem !important; line-height:1.25; margin:0 0 .15rem 0; padding:0; color:{NAVY};}}
.rd-q {{color:#5B6B86; font-size:.9rem; margin-bottom:.8rem;}}
.rd-footer {{margin-top:2rem; padding-top:.6rem; border-top:1px solid #E2E8F0;
  font-size:.78rem; color:#64748B; text-align:center;}}
.rd-footer a {{color:{NAVY};}}
div[data-testid="stMetric"] {{background:{LIGHT}; border-radius:10px; padding:.55rem .7rem; height:100%;}}
div[data-testid="stMetricValue"] {{font-size:1.45rem; color:{NAVY};}}
div[data-testid="stMetricDelta"] {{font-size:.78rem;}}
div[data-testid="stMetricLabel"] p {{font-size:.82rem;}}
.rd-card {{background:{LIGHT}; border-radius:12px; padding:.8rem 1rem; margin-bottom:.6rem;}}
.rd-card .nm {{font-size:1.15rem; font-weight:700; color:{NAVY};}}
.rd-card .sub {{color:#5B6B86; font-size:.86rem;}}
.rd-pill {{display:inline-block; background:white; border:1px solid #D6DEEA; border-radius:999px;
  padding:.05rem .5rem; font-size:.78rem; margin:.25rem .25rem 0 0; color:{NAVY};}}
.rd-pill.warn {{border-color:{ACCENT}; color:{ACCENT};}}
[data-testid="stCode"] pre, [data-testid="stCode"] code {{font-family: "Noto Sans Telugu", "Source Sans 3", "Inter", system-ui, sans-serif !important;
  font-size:.95rem !important; line-height:1.55 !important;}}
h1.rd-title [data-testid="stHeaderActionElements"], h1.rd-title a {{display:none !important;}}
.rd-list {{margin:.2rem 0 .6rem 0; padding-left:1.1rem;}}
.rd-list li {{margin-bottom:.15rem;}}
@media (max-width: 640px) {{
  .block-container {{padding-left: .9rem; padding-right: .9rem; padding-top: 3.2rem;}}
  h1.rd-title {{font-size:1.3rem !important;}}
  div[data-testid="stMetricValue"] {{font-size:1.2rem;}}
  div[data-testid="stMetricLabel"] p {{font-size:.75rem;}}
  div[data-testid="stMetric"] {{padding:.45rem .55rem;}}
  .rd-brand .inst {{margin-left:0;}}
}}
</style>
"""


def inr(x: float | int, short: bool = False) -> str:
    """Indian-style rupees: 125000 -> ₹1,25,000. short=True -> ₹1.25 L."""
    neg = x < 0
    x = abs(float(x))
    if short and x >= 1_00_00_000:
        s = f"₹{x / 1_00_00_000:.2f} Cr"
    elif short and x >= 1_00_000:
        s = f"₹{x / 1_00_000:.2f} L"
    else:
        n = str(int(round(x)))
        if len(n) > 3:
            head, tail = n[:-3], n[-3:]
            groups = []
            while len(head) > 2:
                groups.insert(0, head[-2:])
                head = head[:-2]
            if head:
                groups.insert(0, head)
            n = ",".join(groups) + "," + tail
        s = f"₹{n}"
    return f"-{s}" if neg else s


def fdate(d) -> str:
    """16 Dec 2026."""
    if d is None or (isinstance(d, float) and pd.isna(d)) or d is pd.NaT:
        return ""
    if isinstance(d, str):
        d = pd.to_datetime(d)
    return f"{d.day} {d:%b %Y}"


def fdate_short(d) -> str:
    """16 Dec."""
    return f"{d.day} {d:%b}"


def header(title: str, question: str, chip: str | None = None) -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    i = data.info()
    chip = chip or f"{i['name']}, {i['place']} · as of {fdate(data.as_of())}"
    st.markdown(
        f"""<div class="rd-brand"><span class="logo">Rishabh<span>.</span>Data</span>
        <span class="tag">Registers to results.</span>
        <span class="inst">{chip}</span></div>
        <h1 class="rd-title">{title}</h1><div class="rd-q">{question}</div>""",
        unsafe_allow_html=True,
    )


def footer() -> None:
    st.markdown(
        '<div class="rd-footer">Demo with made-up data. Built by <b>Rishabh.Data</b>, Warangal. '
        'WhatsApp <a href="https://wa.me/919027961898">+91 90279 61898</a></div>',
        unsafe_allow_html=True,
    )


def metrics(items: list[tuple]) -> None:
    """Show metrics two per row. Each item: (label, value) or (label, value, delta, delta_color)."""
    for k in range(0, len(items), 2):
        cols = st.columns(2, wrap=False, gap="small")
        for col, it in zip(cols, items[k:k + 2]):
            label, value, *rest = it
            delta = rest[0] if rest else None
            color = rest[1] if len(rest) > 1 else "normal"
            col.metric(label, value, delta, delta_color=color, delta_arrow="off" if color == "off" else "auto")


def style(fig: go.Figure, height: int = 300, legend: bool = True) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=30, b=8),
        font=dict(family="Inter, system-ui, sans-serif", size=12, color="#334155"),
        paper_bgcolor="white", plot_bgcolor="white",
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="left", x=0, title_text="",
                    font=dict(size=11)),
        showlegend=legend, hoverlabel=dict(font_size=12), title=dict(font=dict(size=14, color=NAVY), x=0),
        colorway=SERIES,
    )
    fig.update_xaxes(showgrid=False, title_text="", automargin=True)
    fig.update_yaxes(gridcolor="#E9EEF5", title_text="", automargin=True, zeroline=False)
    return fig


def lakh_axis(fig: go.Figure, values, axis: str = "y") -> None:
    """Money axis ticks in Indian units (₹50k, ₹1.5L, ₹2Cr) instead of ₹1.5M."""
    import math
    vmax = max([float(v) for v in values if pd.notna(v)] + [1])
    raw = vmax / 4
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    ticks = [step * n for n in range(0, int(vmax / step) + 2)]

    def lab(v):
        if v == 0:
            return "0"
        if v >= 1_00_00_000:
            return f"₹{v / 1_00_00_000:g}Cr"
        if v >= 1_00_000:
            return f"₹{v / 1_00_000:g}L"
        return f"₹{v / 1000:g}k"

    upd = dict(tickvals=ticks, ticktext=[lab(t) for t in ticks], tickprefix="", tickformat="")
    (fig.update_yaxes if axis == "y" else fig.update_xaxes)(**upd)


def chart(fig: go.Figure, key: str | None = None) -> None:
    st.plotly_chart(fig, key=key, config={"displayModeBar": False, "scrollZoom": False, "responsive": True})


def subhead(text: str) -> None:
    st.markdown(f"#### {text}")


def table(df: pd.DataFrame, height: int | str = "auto", column_config: dict | None = None) -> None:
    """Compact table that fits a 390px phone: columns sized to their content, the first takes the rest."""
    cfg: dict = {}
    total = 352
    widths = {}
    for c in df.columns[1:]:
        longest = max([len(str(c))] + [len(str(v)) for v in df[c].head(200)])
        widths[c] = int(min(max(longest * 7.2 + 18, 48), 120))
    first = max(total - sum(widths.values()), 110)
    cfg[df.columns[0]] = st.column_config.Column(width=first)
    for c, w in widths.items():
        cfg[c] = st.column_config.Column(width=w)
    cfg.update(column_config or {})
    st.dataframe(df, hide_index=True, height=height, column_config=cfg, row_height=32)


def today_label(d: dt.date | pd.Timestamp | None) -> str:
    if d is None:
        return ""
    return "today" if pd.Timestamp(d).date() == data.as_of() else f"on {fdate(d)}"
