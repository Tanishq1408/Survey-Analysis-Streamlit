import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import charts, data, theme
from core.theme import callout, kpi, pct, style_fig

df = data.load()
theme.header("Employer support at a glance",
             "What employees say about mental health at work, and where HR can act. Aggregate view only.")

f, label = data.filter_panel(df, "ov")
st.caption(f"Showing **{label}** · {len(f):,} respondents")
if data.too_small(f):
    st.stop()

k, full = data.kpis(f), data.kpis(df)


def vs(key, fmt=pct):
    return "" if len(f) == len(df) else f"all respondents: {fmt(full[key])}"


c = st.columns(3)
with c[0]:
    kpi("Sought treatment", pct(k["treatment"]), vs("treatment") or "balanced target: about half and half")
with c[1]:
    kpi("Work interference", pct(k["interfere"]),
        f"'sometimes' or 'often', of {k['interfere_n']:,} who answered", theme.AMBER)
with c[2]:
    kpi("Family history", pct(k["family"]), vs("family") or "of respondents")
c = st.columns(3)
with c[0]:
    kpi("Benefits offered", pct(k["benefits"]), vs("benefits") or "say yes; the rest say no or don't know")
with c[1]:
    kpi("Fear of consequences", pct(k["consequence"]),
        vs("consequence") or "expect negative effects from speaking up", theme.RUST)
with c[2]:
    kpi("Employer Support Index", f"{k['esi']:.1f}",
        vs("esi", lambda x: f"{x:.1f}") or "0–100, six levers combined", theme.TEAL)

shares = data.lever_shares(f)
UNK = "Don't know / not sure"
worst = shares[UNK].idxmax()
callout(f"<b>Biggest blind spot:</b> {shares.loc[worst, UNK] * 100:.0f}% don't know or aren't sure "
        f"about <b>{worst.lower()}</b>. Don't-know answers are the cheapest gap to close: they point at "
        "communication, not at a missing budget (HR should check which policies really exist).", "info")

left, right = st.columns([1.15, 1])
with left:
    st.plotly_chart(charts.stacked_levers(shares, "How employees answer the six support questions"),
                    width="stretch")
with right:
    g = f.groupby("no_employees").agg(n=("ESI", "size"), esi=("ESI", "mean")).reindex(data.SIZE_ORDER).dropna()
    g = g[g.n >= data.K_MIN]
    fig = go.Figure(go.Bar(x=g.index, y=g.esi, marker_color=theme.TEAL,
                           text=[f"{v:.0f}" for v in g.esi], textposition="outside",
                           customdata=g.n, hovertemplate="%{x}<br>ESI %{y:.1f} (n=%{customdata})<extra></extra>"))
    fig.update_layout(title="Support Index by company size")
    fig.update_yaxes(range=[0, max(60, g.esi.max() * 1.2 if len(g) else 60)])
    st.plotly_chart(style_fig(fig, 330), width="stretch")

st.subheader("Does more support go with less fear?")
bands = pd.cut(f.ESI, [-1, 20, 40, 101], labels=["Low support (<20)", "Medium (20–40)", "High (40+)"])
t = f.assign(band=bands).groupby("band", observed=True).agg(
    n=("ESI", "size"), fear=("mental_health_consequence", lambda s: (s == "Yes").mean() * 100),
    talk=("supervisor", lambda s: (s == "Yes").mean() * 100))
t = t[t.n >= data.K_MIN]
if len(t):
    fig = go.Figure()
    fig.add_bar(x=t.index, y=t.fear, name="Expect negative consequences", marker_color=theme.RUST,
                text=[f"{v:.0f}%" for v in t.fear], textposition="outside")
    fig.add_bar(x=t.index, y=t.talk, name="Would talk to their supervisor", marker_color=theme.TEAL,
                text=[f"{v:.0f}%" for v in t.talk], textposition="outside")
    fig.update_layout(barmode="group")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    st.plotly_chart(style_fig(fig, 320), width="stretch")
callout("Read this as an <b>association</b>, not proof. People who have already sought help may simply know their "
        "employer's offer better (reverse causality), and this is a 2014, mostly-tech sample.", "warn")
