import numpy as np
import plotly.graph_objects as go
import streamlit as st

from core import data, model, theme
from core.data import FEATURES, LEVERS
from core.theme import callout, style_fig

theme.header("Private self-check",
             "A short, anonymous look at how your answers compare with a survey of 1,258 employees. Optional and just for you.")
callout("<b>Advisory only, not a diagnosis.</b> This cannot tell you whether you have a condition, and it is never "
        "shared with your employer or HR. <b>Nothing you enter is saved</b>: it is calculated in this browser "
        "session and disappears when you close the page.", "info")
st.page_link("views/resources.py", label="Need to talk to someone now? Open support resources",
             icon=":material/favorite:")

b = model.get_bundle(include_gender=False)
SKIP = "Prefer not to say"
d = data.load()
countries = [c for c, n in d.country.value_counts().items() if n >= 10]
SHORT = {k: v["label"] for k, v in LEVERS.items()}
SHORT.update({"age": "Age", "country": "Country", "self_employed": "Self-employed", "family_history": "Family history",
              "no_employees": "Company size", "remote_work": "Remote work", "tech_company": "Tech employer",
              "mental_health_consequence": "Fear of consequences (mental)", "phys_health_consequence": "Fear of consequences (physical)",
              "coworkers": "Talk to coworkers", "supervisor": "Talk to supervisor",
              "mental_health_interview": "Mention in interview (mental)", "phys_health_interview": "Mention in interview (physical)",
              "mental_vs_physical": "Employer treats both equally", "obs_consequence": "Saw others suffer consequences"})

answers: dict = {}
with st.form("selfcheck"):
    st.markdown("Skip anything you like: every question has a *Prefer not to say* option.")
    groups = ["About you", "Your workplace", "Support at work", "Speaking up"]
    tabs = st.tabs(groups)
    for tab, grp in zip(tabs, groups):
        with tab:
            for f in b.features:
                g, q, opts = FEATURES[f]
                if g != grp:
                    continue
                if f == "age":
                    c1, c2 = st.columns([2, 1])
                    age = c1.number_input(q, 16, 90, 30)
                    skip_age = c2.checkbox("Skip", key="skip_age")
                    answers["age"] = None if skip_age else float(age)
                elif f == "country":
                    v = st.selectbox(q, [SKIP] + countries + ["Other"], key=f)
                    answers[f] = None if v in (SKIP, "Other") else v
                else:
                    v = st.selectbox(q, [SKIP] + opts, key=f)
                    answers[f] = None if v == SKIP else v
    ok = st.checkbox("I understand this is advisory, not a diagnosis, and that nothing is stored.")
    go_ = st.form_submit_button("Show my result", type="primary", icon=":material/arrow_forward:")

if go_:
    if not ok:
        st.warning("Please tick the box above first.")
        st.stop()
    p, band, drivers = model.predict_one(b, answers)
    colour = {"Low": "#5b7f86", "Medium": theme.TEAL, "High": theme.INK}[band]
    row = b.band_table[b.band_table.band == band].iloc[0]
    st.markdown(
        f'<div class="band" style="background:{colour}"><p>Your answers look similar to people who have sought support:</p>'
        f"<h2>{band}</h2><p>In our held-out test group, <b>{row.sought_treatment * 100:.0f}%</b> of the "
        f"{int(row.people)} people in this band had sought treatment.</p></div>", unsafe_allow_html=True)
    st.write("")
    callout("A band describes a <b>pattern in a survey</b>, not you. Many people in every band do or don't seek support. "
            "If you're struggling, or just curious, talking to someone is always a good option, whatever the band.", "warn")

    if len(drivers):
        drivers = drivers.assign(label=drivers.feature.map(lambda f: SHORT.get(f, f)))
        drivers = drivers.sort_values("pull")
        fig = go.Figure(go.Bar(
            y=drivers.label, x=drivers.pull, orientation="h",
            marker_color=[theme.INK if v > 0 else "#5b7f86" for v in drivers.pull]))
        fig.update_layout(title="What moved your result (patterns in the survey, not causes)")
        fig.update_xaxes(title="← towards Lower          towards Higher →")
        st.plotly_chart(style_fig(fig, 320), width="stretch")
    st.subheader("Support, whatever the result")
    from core.resources import COMPANY_SLOT, RESOURCES
    st.markdown(COMPANY_SLOT)
    for r in RESOURCES:
        st.markdown(f"- **{r['name']}** ({r['region']}): {r['contact']} {('· ' + r['url']) if r['url'] else ''}")
