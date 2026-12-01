import pandas as pd
import streamlit as st

from core import data, theme
from core.data import EXCLUDED, FEATURES
from core.theme import callout, pct

theme.header("Project & data", "Challenge 4 · Healthy employees · MPMD 3.1 · HTW Berlin")
d = data.load()

st.subheader("Where we are in CRISP-DM")
phases = [("Business understanding", "Done", "Customer, KPIs and guardrails agreed"),
          ("Data understanding", "Done", "OSMI survey profiled; two traps found"),
          ("Data preparation", "Done", "Cleaned, de-duplicated, impossible ages fixed"),
          ("Modelling", "Done", "Regularised logistic regression, AUC 0.77"),
          ("Evaluation", "Conditional GO", "Advisory and aggregate use only; fairness gap noted"),
          ("Deployment", "This app", "Prototype for Stefan; pilot needs SMO's own data")]
cols = st.columns(len(phases))
for c, (n, s, t) in zip(cols, phases):
    colour = theme.AMBER if s in ("Conditional GO", "This app") else theme.TEAL
    c.markdown(f"<div class='kpi' style='border-top:6px solid {colour};border-left:1px solid {theme.LINE}'>"
               f"<div class='kpi-l'>{n}</div><b>{s}</b><div class='kpi-n'>{t}</div></div>", unsafe_allow_html=True)

st.subheader("The customer's question")
st.markdown("> *Stefan, SMO HR: “I want healthier employees, but I have no data yet.”*  \n"
            "Our answer: use a public benchmark (OSMI) to show **what HR controls** and **where support is lost**, "
            "and give SMO a ready tool for the day it has its own survey.")

st.subheader("What each KPI means")
kp = pd.DataFrame([
    ("Sought treatment", "Share answering yes to 'have you sought treatment?'", "The target; about 50/50"),
    ("Work interference", "'Sometimes' or 'often', among those who answered", "Blank for 264 people, so read with care"),
    ("Family history", "Share with family history of mental illness", "Context, not something HR can change"),
    ("Benefits offered", "Share saying employer provides mental health benefits", "Lever HR controls"),
    ("Fear of consequences", "Share expecting negative consequences from speaking up", "Culture and trust signal"),
    ("Employer Support Index", "Average of six levers scored 0–1, shown 0–100", "Our definition: 31.4"),
], columns=["KPI", "Definition", "Note"])
st.dataframe(kp, hide_index=True, width="stretch")
callout("<b>To align before publishing:</b> the Power BI report shows an Employer Support Index of 31.2, this app shows "
        f"{d.ESI.mean():.1f}. The scoring of 'not sure' and the five-step leave scale are the likely cause. "
        "One definition should win.", "warn")

st.subheader("Data dictionary")
rows = [(f, g, q) for f, (g, q, _) in FEATURES.items()] + [(k, "Not used", v) for k, v in EXCLUDED.items()]
st.dataframe(pd.DataFrame(rows, columns=["Column", "Group", "Plain-language meaning"]), hide_index=True, width="stretch")

st.subheader("Why we dropped `work_interfere`")
x = pd.crosstab(d.work_interfere.fillna("Blank"), d.treatment)
x["Share who sought treatment"] = x["Yes"] / x.sum(axis=1)
st.dataframe(x.style.format({"Share who sought treatment": "{:.0%}"}), width="stretch")
st.caption("Blank means 'does not apply': it is almost only found among people who never sought treatment. "
           "A model can read the answer from the blank, so we leave the column out.")

st.subheader("Questions we still need Stefan to answer")
for i, q in enumerate([
        "What does 'healthy' mean to you: mental wellbeing, physical health, absence, or all three?",
        "Which decisions should the results support: benefits, workload, programmes?",
        "Is any internal data available, even anonymous survey results or aggregated absence figures?",
        "Who may see the results, at what level of detail, and is the works council involved?",
        "What would make this project a success for you in January?"], 1):
    st.markdown(f"{i}. {q}")
st.caption("Source: OSMI Mental Health in Tech Survey 2014 (1,258 responses after de-duplication). Rebuilt from the team's survey-analysis repository.")
