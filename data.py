"""Data loading, the Employer Support Index (ESI), KPIs and filters."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "osmi_clean.csv"
K_MIN = 10  # smallest group we will ever show (privacy rule: aggregate only)

SIZE_ORDER = ["1-5", "6-25", "26-100", "100-500", "500-1000", "More than 1000"]
TOP_COUNTRIES = ["United States", "United Kingdom", "Canada", "Germany", "Netherlands", "Ireland"]

# The six things HR controls. yes / unknown / no = which answers count as which bucket.
LEVERS = {
    "benefits": dict(label="Mental health benefits", yes=["Yes"], unknown=["Don't know"], no=["No"],
                     target="Yes", ask="Does your employer provide mental health benefits?"),
    "care_options": dict(label="Care options known", yes=["Yes"], unknown=["Not sure"], no=["No"],
                         target="Yes", ask="Do you know the mental health care options your employer provides?"),
    "wellness_program": dict(label="Wellness programme", yes=["Yes"], unknown=["Don't know"], no=["No"],
                             target="Yes", ask="Has your employer discussed mental health in a wellness programme?"),
    "seek_help": dict(label="Help resources", yes=["Yes"], unknown=["Don't know"], no=["No"],
                      target="Yes", ask="Does your employer provide resources on mental health and how to seek help?"),
    "anonymity": dict(label="Anonymity protected", yes=["Yes"], unknown=["Don't know"], no=["No"],
                      target="Yes", ask="Is your anonymity protected if you use treatment resources?"),
    "leave": dict(label="Mental health leave", yes=["Very easy", "Somewhat easy"], unknown=["Don't know"],
                  no=["Somewhat difficult", "Very difficult"], target="Somewhat easy",
                  ask="How easy is it to take medical leave for a mental health condition?"),
}
LEVER_KEYS = list(LEVERS)

# ESI = Employer Support Index, 0-100. Each lever scores 0..1 per respondent, then averaged.
ESI_MAP = {
    "benefits": {"Yes": 1, "Not sure": .5, "Don't know": 0, "No": 0},
    "care_options": {"Yes": 1, "Not sure": .5, "No": 0},
    "wellness_program": {"Yes": 1, "Don't know": 0, "No": 0},
    "seek_help": {"Yes": 1, "Don't know": 0, "No": 0},
    "anonymity": {"Yes": 1, "Don't know": 0, "No": 0},
    "leave": {"Very easy": 1, "Somewhat easy": .75, "Don't know": 0, "Somewhat difficult": .25, "Very difficult": 0},
}

# Plain-language data dictionary (also drives the self-check form and the upload validator).
FEATURES = {
    "age": ("About you", "How old are you?", None),
    "gender": ("About you", "Gender", ["Female", "Male", "Others"]),
    "country": ("About you", "Country you work in", None),
    "self_employed": ("About you", "Are you self-employed?", ["No", "Yes"]),
    "family_history": ("About you", "Family history of mental illness?", ["No", "Yes"]),
    "no_employees": ("Your workplace", "Company size (employees)", SIZE_ORDER),
    "remote_work": ("Your workplace", "Work remotely at least 50% of the time?", ["No", "Yes"]),
    "tech_company": ("Your workplace", "Is your employer mainly a tech company?", ["No", "Yes"]),
    "benefits": ("Support at work", LEVERS["benefits"]["ask"], ["Yes", "No", "Don't know"]),
    "care_options": ("Support at work", LEVERS["care_options"]["ask"], ["Yes", "No", "Not sure"]),
    "wellness_program": ("Support at work", LEVERS["wellness_program"]["ask"], ["Yes", "No", "Don't know"]),
    "seek_help": ("Support at work", LEVERS["seek_help"]["ask"], ["Yes", "No", "Don't know"]),
    "anonymity": ("Support at work", LEVERS["anonymity"]["ask"], ["Yes", "No", "Don't know"]),
    "leave": ("Support at work", LEVERS["leave"]["ask"],
              ["Very easy", "Somewhat easy", "Somewhat difficult", "Very difficult", "Don't know"]),
    "mental_health_consequence": ("Speaking up", "Would discussing a mental health issue with your employer have negative consequences?", ["Yes", "No", "Maybe"]),
    "phys_health_consequence": ("Speaking up", "Would discussing a physical health issue with your employer have negative consequences?", ["Yes", "No", "Maybe"]),
    "coworkers": ("Speaking up", "Would you discuss a mental health issue with coworkers?", ["Yes", "No", "Some of them"]),
    "supervisor": ("Speaking up", "Would you discuss a mental health issue with your direct supervisor?", ["Yes", "No", "Some of them"]),
    "mental_health_interview": ("Speaking up", "Would you raise a mental health issue in a job interview?", ["Yes", "No", "Maybe"]),
    "phys_health_interview": ("Speaking up", "Would you raise a physical health issue in a job interview?", ["Yes", "No", "Maybe"]),
    "mental_vs_physical": ("Speaking up", "Does your employer take mental health as seriously as physical health?", ["Yes", "No", "Don't know"]),
    "obs_consequence": ("Speaking up", "Have you seen coworkers face negative consequences for mental health issues?", ["Yes", "No"]),
}
EXCLUDED = {
    "treatment": "Target: have you sought treatment for a mental health condition?",
    "work_interfere": "EXCLUDED from the model: blank for 264 people, 260 of whom have treatment = No (it leaks the answer).",
}


@st.cache_data(show_spinner=False)
def load() -> pd.DataFrame:
    d = pd.read_csv(DATA_PATH)
    d["age"] = pd.to_numeric(d["age"], errors="coerce")
    d.loc[(d.age < 16) | (d.age > 100), "age"] = np.nan
    d["country_group"] = np.where(d.country.isin(TOP_COUNTRIES), d.country, "Other")
    d["age_band"] = pd.cut(d.age, [0, 24, 34, 44, 120], labels=["<25", "25-34", "35-44", "45+"])
    d["ESI"] = esi(d)
    return d


def esi(d: pd.DataFrame, levers: list[str] | None = None) -> pd.Series:
    """Employer Support Index 0-100 per respondent (mean over available levers)."""
    levers = [k for k in (levers or LEVER_KEYS) if k in d.columns]
    if not levers:
        return pd.Series(np.nan, index=d.index)
    parts = pd.concat([d[k].map(ESI_MAP[k]).astype(float) for k in levers], axis=1)
    return parts.mean(axis=1) * 100


def bucket(series: pd.Series, lever: str) -> pd.Series:
    spec = LEVERS[lever]
    out = pd.Series(np.nan, index=series.index, dtype="object")
    out[series.isin(spec["yes"])] = "Yes / easy"
    out[series.isin(spec["unknown"])] = "Don't know / not sure"
    out[series.isin(spec["no"])] = "No / difficult"
    return out


def lever_shares(d: pd.DataFrame, levers: list[str] | None = None) -> pd.DataFrame:
    """Rows = levers, columns = the three buckets (shares 0..1)."""
    rows = {}
    for k in (levers or LEVER_KEYS):
        if k in d.columns:
            b = bucket(d[k], k).dropna()
            if len(b):
                s = b.value_counts(normalize=True)
                rows[LEVERS[k]["label"]] = {c: float(s.get(c, 0)) for c in ["Yes / easy", "Don't know / not sure", "No / difficult"]}
    return pd.DataFrame(rows).T


def kpis(d: pd.DataFrame) -> dict:
    n = len(d)
    wi = d.work_interfere.dropna()
    return {
        "n": n,
        "treatment": (d.treatment == "Yes").mean(),
        "interfere": wi.isin(["Sometimes", "Often"]).mean() if len(wi) else np.nan,
        "interfere_n": len(wi),
        "family": (d.family_history == "Yes").mean(),
        "benefits": (d.benefits == "Yes").mean(),
        "consequence": (d.mental_health_consequence == "Yes").mean(),
        "esi": d.ESI.mean(),
    }


def filter_panel(df: pd.DataFrame, key: str) -> tuple[pd.DataFrame, str]:
    """Slicers like the Power BI report. Returns the filtered frame and a label of what is active."""
    with st.expander("Filter the view", expanded=False, icon=":material/tune:"):
        c1, c2, c3, c4 = st.columns(4)
        countries = c1.multiselect("Country", TOP_COUNTRIES + ["Other"], key=f"{key}_c", placeholder="All countries")
        sizes = c2.multiselect("Company size", SIZE_ORDER, key=f"{key}_s", placeholder="All sizes")
        tech = c3.segmented_control("Sector", ["Tech", "Non-tech"], key=f"{key}_t", selection_mode="single")
        remote = c4.segmented_control("Remote work", ["Remote", "On-site"], key=f"{key}_r", selection_mode="single")
    m = pd.Series(True, index=df.index)
    active = []
    if countries:
        m &= df.country_group.isin(countries); active.append(", ".join(countries))
    if sizes:
        m &= df.no_employees.isin(sizes); active.append("size " + ", ".join(sizes))
    if tech:
        m &= (df.tech_company == ("Yes" if tech == "Tech" else "No")); active.append(tech)
    if remote:
        m &= (df.remote_work == ("Yes" if remote == "Remote" else "No")); active.append(remote)
    return df[m], " · ".join(active) if active else "All respondents"


def too_small(d: pd.DataFrame) -> bool:
    """Privacy guard: never show numbers for a group below K_MIN."""
    if len(d) < K_MIN:
        st.warning(f"Only {len(d)} respondents match. Groups smaller than {K_MIN} are hidden "
                   "so no individual can be identified. Widen the filter.", icon=":material/lock:")
        return True
    return False
