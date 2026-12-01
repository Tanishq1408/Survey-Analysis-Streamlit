import plotly.graph_objects as go
import streamlit as st

from core import data, simulator, theme
from core.data import LEVERS, LEVER_KEYS
from core.theme import callout, kpi, style_fig

theme.header("Impact simulator",
             "If HR communicated or introduced a support lever, how might employee answers shift? "
             "Move the sliders and see the estimated change.")
callout("This is a <b>what-if based on associations</b> in the survey (it controls for company size, sector, remote work "
        "and country), not a causal forecast. Use it to rank ideas, not to promise results. "
        "'Don't know → Yes' also assumes the policy already exists.", "warn")


def preset(u, n):
    for k in LEVER_KEYS:
        st.session_state[f"u_{k}"] = u
        st.session_state[f"n_{k}"] = n


for k in LEVER_KEYS:
    st.session_state.setdefault(f"u_{k}", 0)
    st.session_state.setdefault(f"n_{k}", 0)

b1, b2, b3, _ = st.columns([1.3, 1.3, 1, 3])
b1.button("Communication push", on_click=preset, args=(50, 0), width="stretch",
          help="Half of the 'don't know' group learns the policy exists")
b2.button("Full programme", on_click=preset, args=(80, 50), width="stretch",
          help="Big communication push and half of the 'no' group gets the policy")
b3.button("Reset", on_click=preset, args=(0, 0), width="stretch")

ctrl, res = st.columns([1.05, 1])
with ctrl:
    st.markdown("**For each lever, how many employees move to the positive answer?**")
    h = st.columns([1.3, 1, 1])
    h[1].caption("Don't know → yes"); h[2].caption("No → yes")
    shifts = {}
    for k in LEVER_KEYS:
        r = st.columns([1.3, 1, 1])
        r[0].markdown(f"<div style='padding-top:.35rem'>{LEVERS[k]['label']}</div>", unsafe_allow_html=True)
        u = r[1].slider("u", 0, 100, key=f"u_{k}", format="%d%%", label_visibility="collapsed")
        n = r[2].slider("n", 0, 100, key=f"n_{k}", format="%d%%", label_visibility="collapsed")
        shifts[k] = (u / 100, n / 100)

with res:
    key = st.selectbox("What do we want to improve?", list(simulator.OUTCOMES),
                       format_func=lambda x: simulator.OUTCOMES[x][0])
    head = st.number_input("Company headcount (to translate into people)", 50, 100000, 500, step=50)
    good_dir = simulator.OUTCOMES[key][3]
    r = simulator.scenario(key, shifts)
    d_pp = r["delta"] * 100
    improving = (d_pp < 0) if good_dir == "down" else (d_pp > 0)
    accent = theme.TEAL if (improving or abs(d_pp) < 0.05) else theme.RUST
    c1, c2 = st.columns(2)
    with c1:
        kpi("Today (survey)", f"{r['baseline'] * 100:.1f}%", "share of employees", theme.GREY)
    with c2:
        kpi("With your changes", f"{r['scenario'] * 100:.1f}%",
            f"{d_pp:+.1f} pp  (likely {r['lo'] * 100:+.1f} to {r['hi'] * 100:+.1f})", accent)
    people = abs(r["delta"]) * head
    if abs(d_pp) < 0.05:
        st.info("Move a slider to see an estimate.")
    else:
        verb = "fewer" if r["delta"] < 0 else "more"
        st.markdown(f"**≈ {people:.0f} {verb} employees** out of {head:,} would say this. "
                    "The range is the middle 80% of 120 resamples of the survey.")

st.subheader("Which lever does the most, on its own?")
if any(v != (0.0, 0.0) for v in shifts.values()):
    o = simulator.one_at_a_time(key, shifts)
    good = (o["Change (pp)"] < 0) if good_dir == "down" else (o["Change (pp)"] > 0)
    fig = go.Figure(go.Bar(y=o["Lever"], x=o["Change (pp)"], orientation="h",
                           marker_color=[theme.TEAL if g else theme.RUST for g in good],
                           text=[f"{v:+.1f}" for v in o["Change (pp)"]], textposition="outside"))
    fig.update_layout(title="Estimated change in percentage points, one lever at a time")
    st.plotly_chart(style_fig(fig, 320), width="stretch")
    st.caption("Same slider values applied to one lever at a time. Levers overlap, so the bars do not simply add up. "
               "A red bar means the survey shows the opposite pattern. That is usually reverse causality (for example, "
               "programmes that exist where people have already needed support), so read it as a question for HR, not a result.")
else:
    st.caption("Pick a preset or move a slider to compare the levers.")
