"""Association-based what-if engine for the Impact Simulator.

For one outcome (e.g. 'expects negative consequences') we fit a logistic regression on the six HR levers
plus company context, bootstrap it 120 times, and ask: if a share of employees moved from 'Don't know'
(or 'No') to the positive answer, how would the predicted outcome rate change?
This is an association in a 2014 survey, not a causal forecast. The page says so, too.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import streamlit as st
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import OneHotEncoder

from core.data import LEVERS, LEVER_KEYS, load

CONTROLS = ["no_employees", "tech_company", "remote_work", "self_employed", "country_group"]
COLS = LEVER_KEYS + CONTROLS
OUTCOMES = {
    "consequence": ("Expect negative consequences from discussing mental health", "mental_health_consequence", "Yes", "down"),
    "supervisor": ("Would talk to their supervisor about it", "supervisor", "Yes", "up"),
    "seriousness": ("Feel mental health is taken as seriously as physical health", "mental_vs_physical", "Yes", "up"),
}
N_BOOT, N_DRAWS = 120, 6


@dataclass
class Sim:
    enc: OneHotEncoder
    coef: np.ndarray      # (1 + N_BOOT, d): row 0 = full-sample fit
    icpt: np.ndarray
    base_rate: float


@st.cache_resource(show_spinner="Fitting the what-if model…")
def get_sim(outcome: str) -> Sim:
    _, col, pos, _ = OUTCOMES[outcome]
    d = load()
    X = d[COLS].astype(str)
    y = (d[col] == pos).astype(int).values
    enc = OneHotEncoder(handle_unknown="ignore", sparse_output=False).fit(X)
    Z = enc.transform(X)
    rng = np.random.default_rng(11)
    coefs, icpts = [], []
    for i in range(N_BOOT + 1):
        idx = np.arange(len(d)) if i == 0 else rng.integers(0, len(d), len(d))
        m = LogisticRegression(C=0.5, max_iter=2000).fit(Z[idx], y[idx])
        coefs.append(m.coef_[0]); icpts.append(m.intercept_[0])
    return Sim(enc, np.array(coefs), np.array(icpts), float(y.mean()))


def _rates(sim: Sim, X: pd.DataFrame) -> np.ndarray:
    z = sim.enc.transform(X.astype(str)) @ sim.coef.T + sim.icpt
    return (1 / (1 + np.exp(-z))).mean(axis=0)  # mean predicted rate per model


def scenario(outcome: str, shifts: dict[str, tuple[float, float]]) -> dict:
    """shifts: lever -> (share of 'Don't know' moved to target, share of 'No' moved to target)."""
    sim = get_sim(outcome)
    d = load()[COLS].copy()
    base = _rates(sim, d)
    rng = np.random.default_rng(5)
    acc = np.zeros_like(base)
    for _ in range(N_DRAWS):
        X2 = d.copy()
        for k in LEVER_KEYS:  # always draw, so the same slider values give the same answer
            u1, u2 = rng.random(len(X2)), rng.random(len(X2))
            su, sn = shifts.get(k, (0.0, 0.0))
            spec = LEVERS[k]
            col = X2[k]
            move = (col.isin(spec["unknown"]) & (u1 < su)) | (col.isin(spec["no"]) & (u2 < sn))
            X2.loc[move, k] = spec["target"]
        acc += _rates(sim, X2)
    scen = acc / N_DRAWS
    delta = scen - base
    return {
        "baseline": float(base[0]), "scenario": float(scen[0]), "delta": float(delta[0]),
        "lo": float(np.percentile(delta[1:], 10)), "hi": float(np.percentile(delta[1:], 90)),
    }


def one_at_a_time(outcome: str, shifts: dict[str, tuple[float, float]]) -> pd.DataFrame:
    rows = []
    for k in LEVER_KEYS:
        r = scenario(outcome, {k: shifts.get(k, (0.0, 0.0))})
        rows.append({"Lever": LEVERS[k]["label"], "Change (pp)": r["delta"] * 100})
    return pd.DataFrame(rows).sort_values("Change (pp)")
