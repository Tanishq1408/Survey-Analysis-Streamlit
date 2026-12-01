"""Advisory model: rebuilt at start-up from the team's published settings.

Same pipeline as the team's notebook (scikit-learn, L1 logistic regression, 75/25 stratified split,
random_state 42). work_interfere is excluded because it leaks the target.
Nothing a user types is stored: predictions run in memory for the current session only.
"""
from __future__ import annotations

import json
import warnings
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import streamlit as st
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, precision_score, recall_score, accuracy_score, roc_auc_score, roc_curve
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from core.data import DATA_PATH, ROOT, load

META = json.load(open(ROOT / "data" / "best_model_meta.json"))
FEATURES_WITH_GENDER: list[str] = META["features"]
FEATURES_NO_GENDER = [f for f in FEATURES_WITH_GENDER if f != "gender"]
LOW_MAX, HIGH_MIN = 0.35, 0.60  # band cut-offs on the predicted probability


def _build(feats: list[str]) -> Pipeline:
    cat = [c for c in feats if c != "age"]
    pre = ColumnTransformer([
        ("numeric", Pipeline([("imputer", SimpleImputer(strategy="median")), ("scaler", StandardScaler())]), ["age"]),
        ("categorical", Pipeline([("imputer", SimpleImputer(strategy="constant", fill_value="Missing")),
                                  ("encoder", OneHotEncoder(handle_unknown="ignore", min_frequency=10))]), cat),
    ])
    clf = LogisticRegression(C=META["best_params"]["model__C"], penalty="l1", solver="liblinear",
                             max_iter=3000, random_state=42, class_weight="balanced")
    return Pipeline([("preprocessor", pre), ("model", clf)])


def band_of(p: float) -> str:
    return "Low" if p < LOW_MAX else ("Medium" if p < HIGH_MIN else "High")


@dataclass
class Bundle:
    pipe: Pipeline
    features: list[str]
    threshold: float
    auc: float
    metrics: dict
    y_test: np.ndarray
    p_test: np.ndarray
    test_gender: np.ndarray
    band_table: pd.DataFrame
    roc: tuple = field(default_factory=tuple)


@st.cache_resource(show_spinner="Preparing the model (a few seconds, once)…")
def get_bundle(include_gender: bool = False) -> Bundle:
    warnings.filterwarnings("ignore")
    df = load().reset_index(drop=True)  # file is already de-duplicated (1,258 rows)
    feats = FEATURES_WITH_GENDER if include_gender else FEATURES_NO_GENDER
    y = df["treatment"].map({"No": 0, "Yes": 1})
    Xtr, Xte, ytr, yte = train_test_split(df[feats], y, test_size=META["test_size"],
                                          random_state=META["random_state"], stratify=y)
    pipe = _build(feats).fit(Xtr, ytr)
    p = pipe.predict_proba(Xte)[:, 1]
    oof = cross_val_predict(_build(feats), Xtr, ytr, cv=StratifiedKFold(5, shuffle=True, random_state=42),
                            method="predict_proba")[:, 1]
    grid = np.linspace(0.25, 0.75, 101)
    thr = float(grid[int(np.argmax([f1_score(ytr, (oof >= t).astype(int)) for t in grid]))])
    pred = (p >= thr).astype(int)
    fpr, tpr, _ = roc_curve(yte, p)
    bands = pd.cut(p, [-0.01, LOW_MAX, HIGH_MIN, 1.01], labels=["Low", "Medium", "High"])
    bt = (pd.DataFrame({"band": bands, "y": yte.values}).groupby("band", observed=False)
          .agg(people=("y", "size"), sought_treatment=("y", "mean")).reset_index())
    return Bundle(
        pipe=pipe, features=feats, threshold=thr, auc=float(roc_auc_score(yte, p)),
        metrics=dict(accuracy=accuracy_score(yte, pred), precision=precision_score(yte, pred),
                     recall=recall_score(yte, pred), f1=f1_score(yte, pred), n_train=len(Xtr), n_test=len(Xte)),
        y_test=yte.values, p_test=p, test_gender=df.loc[Xte.index, "gender"].values,
        band_table=bt, roc=(fpr, tpr),
    )


def fairness_table(b: Bundle) -> pd.DataFrame:
    """Per-gender view on the held-out test set: how often flagged, how many true cases found."""
    rows = []
    pred = (b.p_test >= b.threshold).astype(int)
    for g in ["Female", "Male", "Others"]:
        m = b.test_gender == g
        n = int(m.sum())
        if n == 0:
            continue
        yt = b.y_test[m]
        rows.append({
            "Gender": g, "Test people": n,
            "Actually sought treatment": float(yt.mean()),
            "Flagged by model": float(pred[m].mean()),
            "Cases found (recall)": float(pred[m][yt == 1].mean()) if (yt == 1).any() else np.nan,
            "AUC": float(roc_auc_score(yt, b.p_test[m])) if n >= 20 and len(set(yt)) == 2 else np.nan,
        })
    return pd.DataFrame(rows)


def predict_one(b: Bundle, answers: dict) -> tuple[float, str, pd.DataFrame]:
    """answers: feature -> value or None (skipped). Returns probability, band, driver table."""
    row = pd.DataFrame([{f: (answers.get(f) if answers.get(f) is not None else np.nan) for f in b.features}])
    for c in row.columns:
        if c != "age":
            row[c] = row[c].astype(object)
    row["age"] = pd.to_numeric(row["age"], errors="coerce")
    p = float(b.pipe.predict_proba(row)[0, 1])

    pre, clf = b.pipe.named_steps["preprocessor"], b.pipe.named_steps["model"]
    Xt = pre.transform(row)
    Xt = Xt.toarray() if hasattr(Xt, "toarray") else np.asarray(Xt)
    contrib = Xt[0] * clf.coef_[0]
    names = [n.split("__", 1)[1] for n in pre.get_feature_names_out()]
    agg: dict[str, float] = {}
    for name, c in zip(names, contrib):
        feat = "age" if name == "age" else max((f for f in b.features if name.startswith(f + "_")), key=len, default=name)
        agg[feat] = agg.get(feat, 0.0) + float(c)
    drivers = (pd.DataFrame({"feature": list(agg), "pull": list(agg.values())})
               .query("abs(pull) > 0.02").sort_values("pull", key=abs, ascending=False).head(8))
    return p, band_of(p), drivers
