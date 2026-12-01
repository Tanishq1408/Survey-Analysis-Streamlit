import pandas as pd
import streamlit as st

from core import charts, data, theme
from core.data import LEVERS, LEVER_KEYS
from core.theme import callout, pct

df = data.load()
theme.header("Support gap finder",
             "For each lever HR controls: is support missing, or do employees just not know about it?")

f, label = data.filter_panel(df, "gp")
st.caption(f"Showing **{label}** · {len(f):,} respondents")
if data.too_small(f):
    st.stop()

shares = data.lever_shares(f)


def verdict(r):
    u, n, y = r["Don't know / not sure"], r["No / difficult"], r["Yes / easy"]
    if u >= 0.40 and u >= n:
        return "Communication gap", "Check it exists, then say it louder"
    if n >= 0.40 and n > u:
        return "Programme gap", "Seen as missing or hard: needs a decision"
    if y >= 0.50:
        return "Mostly covered", "Keep visible; watch don't-know"
    return "Mixed picture", "No single story: see segments"


tbl = shares.copy()
tbl[["Type of gap", "What it suggests"]] = tbl.apply(lambda r: pd.Series(verdict(r)), axis=1)
tbl = tbl.sort_values("Don't know / not sure", ascending=False)

st.subheader("Priority list")
show = tbl.copy()
for col in ["Yes / easy", "Don't know / not sure", "No / difficult"]:
    show[col] = show[col].map(lambda v: pct(v, 0))
show.index.name = "Lever"
st.dataframe(show, width="stretch")
callout("<b>Important:</b> 'Don't know' can also mean the policy does not exist. The survey tells us what employees "
        "<i>believe</i>. Stefan's team can settle it in an afternoon by checking the real policy register.", "warn")

st.subheader("Where is support lost?")
seg = st.radio("Compare by", ["Company size", "Country", "Sector", "Remote work"], horizontal=True)
spec = {"Company size": ("no_employees", data.SIZE_ORDER),
        "Country": ("country_group", data.TOP_COUNTRIES + ["Other"]),
        "Sector": ("tech_company", ["Yes", "No"]), "Remote work": ("remote_work", ["Yes", "No"])}[seg]
g = f.copy()
if seg == "Sector":
    g["tech_company"] = g.tech_company.map({"Yes": "Tech", "No": "Non-tech"}); spec = (spec[0], ["Tech", "Non-tech"])
if seg == "Remote work":
    g["remote_work"] = g.remote_work.map({"Yes": "Remote", "No": "On-site"}); spec = (spec[0], ["Remote", "On-site"])
fig, hidden = charts.segment_heatmap(g, spec[0], spec[1])
st.plotly_chart(fig, width="stretch")
st.caption("Cells show the share answering 'yes / easy'. Darker teal = better covered.")
if hidden:
    st.caption(f":material/lock: Hidden (fewer than {data.K_MIN} people): {', '.join(hidden)}")

weak = tbl.index[0]
callout(f"<b>Where I'd start:</b> {weak.lower()}. {tbl.loc[weak, 'What it suggests']}", "info")
