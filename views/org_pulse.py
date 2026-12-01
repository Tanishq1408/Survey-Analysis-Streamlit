import io

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import data, theme
from core.data import ESI_MAP, K_MIN, LEVERS, LEVER_KEYS
from core.theme import callout, kpi, pct, style_fig

theme.header("Our pulse vs the benchmark",
             "SMO has no survey data yet. When it does, upload it here and compare it with the OSMI benchmark in seconds.")
callout("<b>Files are processed in memory and never saved.</b> Groups with fewer than "
        f"{K_MIN} people are hidden automatically. Do not upload names, emails or free-text comments.", "info")

SYN = {"y": "Yes", "yes": "Yes", "true": "Yes", "1": "Yes", "n": "No", "no": "No", "false": "No", "0": "No",
       "dont know": "Don't know", "don't know": "Don't know", "unknown": "Don't know", "idk": "Don't know",
       "not sure": "Not sure", "unsure": "Not sure"}
CANON = {k: {v.lower(): v for v in m} for k, m in ESI_MAP.items()}

bench = data.load()


def template_csv() -> bytes:
    row = {"group": "Department A", **{k: "Yes" for k in LEVER_KEYS}}
    row["care_options"] = "Not sure"; row["leave"] = "Somewhat easy"; row["anonymity"] = "Don't know"
    return pd.DataFrame([row]).to_csv(index=False).encode()


def demo_frame() -> pd.DataFrame:
    rng = np.random.default_rng(3)
    s = bench.sample(320, random_state=3)[LEVER_KEYS].reset_index(drop=True)
    s.insert(0, "group", rng.choice(["Engineering", "Sales", "Operations", "Admin"], len(s), p=[.4, .25, .25, .1]))
    return s


c1, c2, c3 = st.columns([1.6, 1, 1])
up = c1.file_uploader("Upload a CSV (one row per respondent)", type="csv")
use_demo = c2.toggle("Use demo data", help="A resample of the OSMI survey with random department labels. NOT real SMO data.")
c3.download_button("Template CSV", template_csv(), "pulse_template.csv", "text/csv", width="stretch",
                   icon=":material/download:")
st.caption("Columns: any of " + ", ".join(f"`{k}`" for k in LEVER_KEYS) + ", plus an optional grouping column "
           "(department, site…). Answers are matched to the survey wording (Yes / No / Don't know …).")

if up is None and not use_demo:
    st.info("Upload a file or switch on the demo to see how the comparison works.")
    st.stop()

raw = demo_frame() if use_demo else pd.read_csv(io.BytesIO(up.getvalue()))
if use_demo:
    callout("<b>Demo data</b>: resampled OSMI answers with random departments. The differences you see are noise.", "warn")

lev_in = [k for k in LEVER_KEYS if k in raw.columns]
if not lev_in:
    st.error("None of the six support columns were found. Download the template to see the expected names.")
    st.stop()

org = raw.copy()
bad = {}
for k in lev_in:
    s = org[k].astype(str).str.strip().str.lower().map(lambda v: SYN.get(v, v))
    mapped = s.map(lambda v: CANON[k].get(str(v).lower()))
    bad[k] = int((mapped.isna() & org[k].notna()).sum())
    org[k] = mapped
if any(bad.values()):
    st.warning("Some answers could not be matched and were ignored: "
               + ", ".join(f"{k}: {v}" for k, v in bad.items() if v))
if len(org) < K_MIN:
    st.error(f"Only {len(org)} rows. At least {K_MIN} are needed."); st.stop()

org["ESI"] = data.esi(org, lev_in)
b_esi = data.esi(bench, lev_in).mean()
partial = len(lev_in) < len(LEVER_KEYS)

c = st.columns(3)
with c[0]:
    kpi("Respondents", f"{len(org):,}", f"{len(lev_in)} of 6 support questions found", theme.GREY)
with c[1]:
    kpi("Your Support Index", f"{org.ESI.mean():.1f}", "same scoring as the benchmark" + (" (subset of levers)" if partial else ""))
with c[2]:
    diff = org.ESI.mean() - b_esi
    kpi("vs OSMI benchmark", f"{diff:+.1f}", f"benchmark {b_esi:.1f}", theme.TEAL if diff >= 0 else theme.RUST)

mine = data.lever_shares(org, lev_in)["Yes / easy"] * 100
ref = data.lever_shares(bench, lev_in)["Yes / easy"] * 100
fig = go.Figure()
fig.add_bar(y=mine.index, x=mine.values, name="Your organisation", orientation="h", marker_color=theme.TEAL,
            text=[f"{v:.0f}%" for v in mine], textposition="outside")
fig.add_bar(y=ref.index, x=ref.values, name="OSMI benchmark", orientation="h", marker_color=theme.LINE,
            text=[f"{v:.0f}%" for v in ref], textposition="outside")
fig.update_layout(barmode="group", title="Share who say 'yes / easy'")
fig.update_xaxes(range=[0, 100], ticksuffix="%")
st.plotly_chart(style_fig(fig, 340), width="stretch")

others = [c_ for c_ in raw.columns if c_ not in LEVER_KEYS]
if others:
    gcol = st.selectbox("Break down by", others, index=others.index("group") if "group" in others else 0)
    g = org.groupby(gcol).filter(lambda x: len(x) >= K_MIN)
    hidden = org[gcol].nunique() - g[gcol].nunique()
    if len(g):
        rows = {f"{n}  (n={len(x)})": {LEVERS[k]["label"]: (x[k] == "Yes").mean() * 100 if k != "leave"
                                        else x[k].isin(["Very easy", "Somewhat easy"]).mean() * 100 for k in lev_in}
                for n, x in g.groupby(gcol)}
        m = pd.DataFrame(rows).T
        hm = go.Figure(go.Heatmap(z=m.values, x=m.columns, y=m.index, zmin=0, zmax=80,
                                  colorscale=[[0, "#f6f4ef"], [1, theme.TEAL]],
                                  text=[[f"{v:.0f}%" for v in r] for r in m.values], texttemplate="%{text}"))
        hm.update_yaxes(autorange="reversed")
        hm.update_layout(title=f"Support by {gcol}: where is it weakest?")
        st.plotly_chart(style_fig(hm, 90 + 48 * len(m)), width="stretch")
    if hidden:
        st.caption(f":material/lock: {hidden} group(s) hidden because they have fewer than {K_MIN} people.")
