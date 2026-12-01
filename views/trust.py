import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core import model, theme
from core.theme import callout, kpi, style_fig

theme.header("Trust centre", "How good is the model, who does it work worse for, and what we promise never to do.")
callout("<b>Verdict: conditional GO.</b> The model is useful as a <i>private, advisory</i> self-check and for "
        "<i>aggregate</i> analysis. It is not accurate enough, nor fair enough, for any decision about a person.", "warn")

b0 = model.get_bundle(False)   # default: without gender
b1 = model.get_bundle(True)    # original published model

st.subheader("Performance on people the model never saw")
c = st.columns(4)
with c[0]:
    kpi("Ranking quality (AUC)", f"{b0.auc:.2f}", f"original model with gender: {b1.auc:.2f}")
with c[1]:
    kpi("Accuracy", f"{b0.metrics['accuracy'] * 100:.0f}%", f"{b0.metrics['n_test']} held-out people", theme.GREY)
with c[2]:
    kpi("Cases found (recall)", f"{b0.metrics['recall'] * 100:.0f}%", "of people who sought treatment", theme.TEAL)
with c[3]:
    kpi("Flags that were right", f"{b0.metrics['precision'] * 100:.0f}%", "precision", theme.AMBER)
lo, hi = model.META["test_auc_ci95"]
st.caption(f"AUC 0.5 = coin flip, 1.0 = perfect. The original model's 95% interval is {lo:.2f}–{hi:.2f}: "
           "decent, not strong. About 3 in 10 predictions are wrong.")

left, right = st.columns(2)
with left:
    fig = go.Figure()
    fig.add_scatter(x=b0.roc[0], y=b0.roc[1], name=f"Default, no gender (AUC {b0.auc:.2f})", line=dict(color=theme.TEAL, width=3))
    fig.add_scatter(x=b1.roc[0], y=b1.roc[1], name=f"With gender (AUC {b1.auc:.2f})", line=dict(color=theme.AMBER, width=2, dash="dot"))
    fig.add_scatter(x=[0, 1], y=[0, 1], name="Coin flip", line=dict(color=theme.GREY, dash="dash"))
    fig.update_layout(title="ROC curve (test set)", xaxis_title="False alarms", yaxis_title="Cases found",
                      legend=dict(y=-0.32), margin=dict(b=100))
    st.plotly_chart(style_fig(fig, 340), width="stretch")
with right:
    bt = b0.band_table
    fig = go.Figure(go.Bar(x=bt.band.astype(str), y=bt.sought_treatment * 100, marker_color=["#5b7f86", theme.TEAL, theme.INK],
                           text=[f"{v * 100:.0f}%<br>n={n}" for v, n in zip(bt.sought_treatment, bt.people)], textposition="outside"))
    fig.update_layout(title="Do the bands mean something? Share who sought treatment")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    st.plotly_chart(style_fig(fig, 340), width="stretch")
st.caption(f"Bands: Low below {model.LOW_MAX:.0%}, Medium to {model.HIGH_MIN:.0%}, High above, on the predicted probability. "
           "The bands separate groups well, which is why the app shows bands and never a yes/no.")

st.subheader("Fairness check by gender")
ft0, ft1 = model.fairness_table(b0), model.fairness_table(b1)
tab = ft1.assign(Model="With gender").pipe(lambda x: pd.concat([x, ft0.assign(Model="Default (no gender)")]))
tab["AUC"] = pd.to_numeric(tab["AUC"], errors="coerce")
tab = tab[["Model", "Gender", "Test people", "Actually sought treatment", "Flagged by model", "Cases found (recall)", "AUC"]]
fmt = {c_: "{:.0%}" for c_ in ["Actually sought treatment", "Flagged by model", "Cases found (recall)"]}
fmt["AUC"] = "{:.2f}"
st.dataframe(tab.style.format(fmt, na_rep="–"), width="stretch", hide_index=True)
callout("<b>What this shows:</b> with gender, women are flagged far more often than men (and the model ranks women less "
        "reliably: AUC about 0.55). Removing gender narrows the gap but does not close it, partly because the survey's "
        "base rates differ by gender. 'Others' has only 6 test people, so no conclusion is possible. "
        "That is why the default model leaves gender out and why we never use scores for decisions.", "warn")

st.subheader("Our guardrails, and how the app keeps them")
st.markdown("""
| Promise | How this app keeps it |
|---|---|
| Voluntary and advisory | The self-check needs a ticked consent box and every question can be skipped |
| No hiring or HR decisions | There is no individual-level output anywhere on the HR pages |
| No names, no stored answers | Predictions run in memory; the code never writes user input to disk or a database |
| Aggregate only | Every HR chart hides groups with fewer than 10 people |
| Bands, not yes/no | Results are Low / Medium / High with the real hit-rate of each band |
| Free text never collected | There is no free-text input in the app |
| Support always visible | Resources are linked from the sidebar and shown after every result |
""")
st.subheader("Known limits")
st.markdown("""
- **2014, self-selected, mostly tech workers.** Not a picture of SMO today.
- **Reverse causality:** employees who sought help may simply know the benefits better.
- **`work_interfere` is excluded** because it is blank for 264 people, 260 of whom did not seek treatment. Using it would inflate accuracy and mean nothing.
- **Associations, not causes.** The simulator ranks ideas; it does not forecast.
""")
