"""Look and feel shared by every page: palette, CSS, small UI helpers."""
from __future__ import annotations

import plotly.graph_objects as go
import streamlit as st

INK = "#1f2a30"
CREAM = "#f6f4ef"
TEAL = "#1d7a6f"
AMBER = "#e9a23b"
RUST = "#b5483a"
GREY = "#6a7179"
LINE = "#ddd9cf"

# One meaning per colour, everywhere in the app:
# teal = support is there / good, amber = people don't know, rust = missing / difficult
ANSWER_COLORS = {
    "Yes / easy": TEAL,
    "Don't know / not sure": AMBER,
    "No / difficult": RUST,
}

CSS = f"""
<style>
h1, h2, h3 {{ font-family: Georgia, 'Times New Roman', serif !important; font-weight: 500 !important; color: {INK}; }}
.block-container {{ padding-top: 2.2rem; max-width: 1180px; }}
.kpi {{ margin-bottom:12px; background:#fff; border:1px solid {LINE}; border-radius:14px; padding:14px 16px; height:100%; }}
.kpi-l {{ font-size:0.78rem; color:{GREY}; text-transform:uppercase; letter-spacing:.04em; }}
.kpi-v {{ font-size:2.1rem; font-weight:700; color:{INK}; line-height:1.15; }}
.kpi-n {{ font-size:0.8rem; color:{GREY}; }}
.callout {{ border-radius:12px; padding:14px 18px; margin:6px 0 14px; font-size:0.95rem; }}
.callout.info  {{ background:#e8f2f0; border-left:6px solid {TEAL}; }}
.callout.warn  {{ background:#fbf0dc; border-left:6px solid {AMBER}; }}
.callout.alert {{ background:#f6e3df; border-left:6px solid {RUST}; }}
.band {{ border-radius:16px; padding:22px 26px; color:#fff; }}
.band h2 {{ color:#fff !important; margin:0; }}
.band p {{ margin:4px 0 0; opacity:.95; }}
.pill {{ display:inline-block; padding:2px 10px; border-radius:99px; font-size:.78rem; background:#e8f2f0; color:{TEAL}; margin-right:6px; }}
.small {{ font-size:.82rem; color:{GREY}; }}
section[data-testid="stSidebar"] {{ border-right:1px solid {LINE}; }}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def header(title: str, subtitle: str = "") -> None:
    st.title(title)
    if subtitle:
        st.caption(subtitle)


def kpi(label: str, value: str, note: str = "", accent: str = TEAL) -> None:
    st.markdown(
        f'<div class="kpi" style="border-left:6px solid {accent}">'
        f'<div class="kpi-l">{label}</div><div class="kpi-v">{value}</div>'
        f'<div class="kpi-n">{note}</div></div>',
        unsafe_allow_html=True,
    )


def callout(text: str, kind: str = "info") -> None:
    st.markdown(f'<div class="callout {kind}">{text}</div>', unsafe_allow_html=True)


def style_fig(fig: go.Figure, height: int = 340) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=44, b=48),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Helvetica, Arial, sans-serif", color=INK, size=13),
        legend=dict(orientation="h", yanchor="top", y=-0.14, x=0, title=None),
        title=dict(font=dict(family="Georgia, serif", size=17)),
    )
    fig.update_xaxes(gridcolor=LINE, zeroline=False)
    fig.update_yaxes(gridcolor=LINE, zeroline=False)
    return fig


def pct(x: float, digits: int = 1) -> str:
    return f"{x * 100:.{digits}f}%"
