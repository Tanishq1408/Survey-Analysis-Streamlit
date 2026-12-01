"""Reusable charts."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from core import theme
from core.data import K_MIN, LEVERS, LEVER_KEYS, bucket


def stacked_levers(shares: pd.DataFrame, title: str = "") -> go.Figure:
    """100% stacked horizontal bars: how employees answer each support question."""
    order = shares.sort_values("Yes / easy").index  # least-supported at the bottom is easy to spot
    fig = go.Figure()
    for col in ["Yes / easy", "Don't know / not sure", "No / difficult"]:
        fig.add_bar(y=order, x=shares.loc[order, col] * 100, name=col, orientation="h",
                    marker_color=theme.ANSWER_COLORS[col],
                    text=[f"{v * 100:.0f}%" if v >= 0.08 else "" for v in shares.loc[order, col]], textposition="inside",
                    insidetextanchor="middle", textfont=dict(color="#fff"),
                    hovertemplate="%{y}<br>" + col + ": %{x:.1f}%<extra></extra>")
    fig.update_layout(barmode="stack", title=title)
    fig.update_xaxes(range=[0, 100], ticksuffix="%")
    return theme.style_fig(fig, height=330)


def segment_heatmap(df: pd.DataFrame, segment: str, order: list[str] | None = None) -> tuple[go.Figure, list[str]]:
    """Share answering 'Yes / easy' per lever for each segment value. Hides groups smaller than K_MIN."""
    rows, hidden = {}, []
    groups = order or sorted(df[segment].dropna().unique())
    for g in groups:
        sub = df[df[segment] == g]
        if len(sub) < K_MIN:
            if len(sub):
                hidden.append(str(g))
            continue
        rows[f"{g}  (n={len(sub)})"] = {
            LEVERS[k]["label"]: (bucket(sub[k], k) == "Yes / easy").mean() * 100 for k in LEVER_KEYS}
    m = pd.DataFrame(rows).T
    fig = go.Figure(go.Heatmap(
        z=m.values, x=m.columns, y=m.index, zmin=0, zmax=80,
        colorscale=[[0, "#f6f4ef"], [1, theme.TEAL]],
        text=[[f"{v:.0f}%" for v in r] for r in m.values], texttemplate="%{text}",
        hovertemplate="%{y}<br>%{x}: %{z:.0f}% say yes / easy<extra></extra>", colorbar=dict(title="% yes")))
    fig.update_yaxes(autorange="reversed")
    return theme.style_fig(fig, height=80 + 46 * max(len(m), 2)), hidden
