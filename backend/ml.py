"""Introductory machine learning: classification and regression with readable results."""
import json
import uuid
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pandas.api import types as pt
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, mean_absolute_error,
                             mean_squared_error, precision_score, r2_score, recall_score)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from profiling import kind_of
from charts import PALETTE

ALGOS = {
    "linear": "Linear / logistic model (simple, easy to explain)",
    "tree": "Decision tree (rule-based, shallow)",
    "forest": "Random forest (usually most accurate)",
}


class MLError(ValueError):
    pass


def detect_task(s: pd.Series) -> str:
    if pt.is_numeric_dtype(s) and not pt.is_bool_dtype(s) and s.nunique() > 10:
        return "regression"
    return "classification"


def _expand_dates(X: pd.DataFrame) -> pd.DataFrame:
    X = X.copy()
    for c in [c for c in X.columns if pt.is_datetime64_any_dtype(X[c])]:
        X[f"{c}__year"], X[f"{c}__month"], X[f"{c}__weekday"] = X[c].dt.year, X[c].dt.month, X[c].dt.dayofweek
        X = X.drop(columns=c)
    return X


def _estimator(task, algo, seed=42):
    if task == "classification":
        return {"linear": LogisticRegression(max_iter=1000),
                "tree": DecisionTreeClassifier(max_depth=5, random_state=seed),
                "forest": RandomForestClassifier(n_estimators=150, random_state=seed, n_jobs=-1)}[algo]
    return {"linear": LinearRegression(), "tree": DecisionTreeRegressor(max_depth=5, random_state=seed),
            "forest": RandomForestRegressor(n_estimators=150, random_state=seed, n_jobs=-1)}[algo]


def _fig(fig, h=340):
    fig.update_layout(template="plotly_white", margin=dict(l=50, r=20, t=40, b=45), height=h,
                      colorway=PALETTE, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Segoe UI, Helvetica, Arial, sans-serif", size=12))
    return json.loads(fig.to_json())


def train(df: pd.DataFrame, target: str, features: list, algo: str = "forest", task: str = "auto",
          test_size: float = 0.25) -> tuple:
    if target not in df.columns:
        raise MLError(f"Target '{target}' not found.")
    if algo not in ALGOS:
        raise MLError("Unknown algorithm.")
    features = [f for f in features if f != target and f in df.columns]
    if not features:
        raise MLError("Choose at least one feature column.")
    data = df.dropna(subset=[target])
    if len(data) < 30:
        raise MLError("Need at least 30 rows with a known target value.")
    y = data[target]
    task = detect_task(y) if task == "auto" else task
    if task == "classification":
        if y.nunique() > 20:
            raise MLError("The target has more than 20 distinct values, so classification does not fit. Try regression.")
        if y.nunique() < 2:
            raise MLError("The target has only one class.")
        y = y.astype(str)
    elif not pt.is_numeric_dtype(y):
        raise MLError("Regression needs a numeric target.")

    X = _expand_dates(data[features])
    dropped = [c for c in X.columns if kind_of(X[c]) == "text"]
    X = X.drop(columns=dropped)
    num = [c for c in X.columns if pt.is_numeric_dtype(X[c]) and not pt.is_bool_dtype(X[c])]
    cat = [c for c in X.columns if c not in num]
    for c in cat:
        X[c] = X[c].astype(object).where(X[c].notna(), np.nan).astype(str).where(X[c].notna(), np.nan)
    if not num and not cat:
        raise MLError("None of the chosen features are usable (free-text columns are skipped).")

    pre = ColumnTransformer([
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num),
        ("cat", Pipeline([("imp", SimpleImputer(strategy="most_frequent")),
                          ("oh", OneHotEncoder(handle_unknown="ignore"))]), cat),
    ])
    pipe = Pipeline([("pre", pre), ("model", _estimator(task, algo))])
    strat = y if task == "classification" and y.value_counts().min() >= 2 else None
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=test_size, random_state=42, stratify=strat)
    pipe.fit(Xtr, ytr)
    pred = pipe.predict(Xte)

    base = (DummyClassifier(strategy="most_frequent") if task == "classification"
            else DummyRegressor(strategy="mean")).fit(Xtr, ytr).predict(Xte)
    cv = cross_val_score(pipe, X, y, cv=5, scoring="accuracy" if task == "classification" else "r2")

    metrics, plots, notes = {}, {}, []
    if task == "classification":
        acc, bacc = accuracy_score(yte, pred), accuracy_score(yte, base)
        metrics = {"accuracy": acc, "baseline_accuracy": bacc,
                   "precision": precision_score(yte, pred, average="weighted", zero_division=0),
                   "recall": recall_score(yte, pred, average="weighted", zero_division=0),
                   "f1": f1_score(yte, pred, average="weighted", zero_division=0),
                   "cv_mean": cv.mean(), "cv_std": cv.std()}
        labels = sorted(y.unique())
        cm = confusion_matrix(yte, pred, labels=labels)
        f = px.imshow(cm, x=labels, y=labels, text_auto=True, color_continuous_scale="Blues",
                      labels=dict(x="Predicted", y="Actual", color="Rows"))
        f.update_layout(title="Confusion matrix (test rows)", title_x=0)
        plots["main"] = _fig(f)
        notes.append(f"On {len(yte)} unseen rows the model predicted '{target}' correctly {acc:.0%} of the time. "
                     f"Always guessing the most common class would score {bacc:.0%}.")
        if acc - bacc < 0.03:
            notes.append("The model barely beats the naive guess, so these features may not predict the target well.")
    else:
        rmse = float(np.sqrt(mean_squared_error(yte, pred)))
        metrics = {"r2": r2_score(yte, pred), "mae": mean_absolute_error(yte, pred), "rmse": rmse,
                   "baseline_mae": mean_absolute_error(yte, base), "cv_mean": cv.mean(), "cv_std": cv.std()}
        f = px.scatter(x=yte, y=pred, opacity=.6, labels=dict(x=f"Actual {target}", y=f"Predicted {target}"))
        lo, hi = float(min(yte.min(), pred.min())), float(max(yte.max(), pred.max()))
        f.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", name="Perfect prediction",
                               line=dict(color="#111827", dash="dash")))
        f.update_layout(title="Actual vs predicted (test rows)", title_x=0, showlegend=False)
        plots["main"] = _fig(f)
        notes.append(f"The model explains {metrics['r2']:.0%} of the variation in '{target}' on unseen rows. "
                     f"Its average error is {metrics['mae']:.3g}, compared with {metrics['baseline_mae']:.3g} for always predicting the average.")
        if metrics["r2"] < 0.2:
            notes.append("Low R-squared: the chosen features explain little of the target.")
    if cv.std() > 0.08:
        notes.append("Accuracy varies noticeably between data splits, so treat the result with caution.")

    # Permutation importance on the original columns: how much does shuffling each one hurt?
    sub = min(len(Xte), 1500)
    idx = np.random.default_rng(0).choice(len(Xte), sub, replace=False)
    pi = permutation_importance(pipe, Xte.iloc[idx], yte.iloc[idx], n_repeats=5, random_state=0,
                                scoring="accuracy" if task == "classification" else "r2")
    imp = pd.DataFrame({"feature": X.columns, "importance": pi.importances_mean}).sort_values("importance")
    imp["importance"] = imp["importance"].clip(lower=0)
    f = px.bar(imp.tail(12), x="importance", y="feature", orientation="h")
    f.update_layout(title="Which columns matter most", title_x=0)
    f.update_xaxes(title="Score drop when the column is shuffled")
    f.update_yaxes(title="")
    plots["importance"] = _fig(f)
    top = imp.sort_values("importance", ascending=False).head(3)
    top = [r.feature for r in top.itertuples() if r.importance > 0]
    if top:
        notes.append("Most influential columns: " + ", ".join(top) + ".")
    if task == "classification" and metrics["accuracy"] >= 0.99 or task == "regression" and metrics["r2"] >= 0.99:
        notes.append("Near-perfect score: a feature may be a direct giveaway of the target (data leakage). "
                     "Check the top columns and remove any that would not be known at prediction time.")
    if dropped:
        notes.append("Skipped free-text columns: " + ", ".join(dropped) + ".")

    schema = []
    for c in X.columns:
        if c in num:
            schema.append({"name": c, "kind": "numeric", "default": float(X[c].median())})
        else:
            vals = [str(v) for v in X[c].dropna().value_counts().head(50).index]
            schema.append({"name": c, "kind": "categorical", "values": vals, "default": vals[0] if vals else ""})
    sample = [dict(zip(["actual", "predicted"], [str(a), str(b)])) for a, b in zip(yte.head(8), pred[:8])]
    mid = uuid.uuid4().hex[:8]
    model = {"pipe": pipe, "task": task, "features": features, "columns": list(X.columns), "target": target,
             "classes": sorted(y.unique()) if task == "classification" else None}
    result = {"model_id": mid, "task": task, "algorithm": algo, "target": target, "n_train": len(Xtr),
              "n_test": len(Xte), "metrics": {k: float(v) for k, v in metrics.items()}, "plots": plots,
              "notes": notes, "schema": schema, "sample_predictions": sample}
    return mid, model, result


def predict(model: dict, values: dict) -> dict:
    row = {}
    for c in model["columns"]:
        v = values.get(c)
        row[c] = np.nan if v in (None, "") else v
    X = pd.DataFrame([row])
    for c in X.columns:
        if "__" not in c or True:
            try:
                X[c] = pd.to_numeric(X[c]) if c in values and isinstance(values[c], (int, float)) else X[c]
            except Exception:
                pass
    pipe = model["pipe"]
    out = {"prediction": pipe.predict(X)[0]}
    if model["task"] == "classification" and hasattr(pipe, "predict_proba"):
        pr = pipe.predict_proba(X)[0]
        out["probabilities"] = {str(c): float(p) for c, p in zip(pipe.classes_, pr)}
        out["prediction"] = str(out["prediction"])
    else:
        out["prediction"] = float(out["prediction"])
    return out
