"""Baseline models, SHAP explanations in plain words, and a per-group fairness check.

Works for any table: the caller picks a target column and feature columns.
No Streamlit imports here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from functools import partial
from typing import Any, cast

import numpy as np
import pandas as pd
import shap
from fairlearn.metrics import MetricFrame, count, selection_rate
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from app.core.data import infer_roles, positive_label_guess, to_binary

LOGISTIC = "Logistic regression"
BOOSTING = "Gradient boosting"
SEP = "§"  # joins column and category in one-hot feature names, so we can map back
MIN_ROWS = 30
EXCLUDED_ROLES = {"id", "text", "empty", "date", "latitude", "longitude"}


class ModelError(Exception):
    """A plain-language reason the model can't be trained on this selection."""


@dataclass
class ModelRun:
    target: str
    positive: str | None
    features: list[str]
    models: dict[str, Pipeline]
    metrics: dict[str, dict]
    X_test: pd.DataFrame
    y_test: pd.Series
    proba: dict[str, np.ndarray]
    feature_names_out: dict[str, list[str]]
    X_train: pd.DataFrame = field(repr=False, default_factory=pd.DataFrame)
    categorical: list[str] = field(default_factory=list)


def suggest_features(df: pd.DataFrame, target: str) -> list[str]:
    """Columns worth learning from: not IDs, free text, dates, coordinates or the target itself.

    Columns sharing the target's first word (e.g. `days_to_lab_result` for `lab_result`) are
    left out too, because they are often only known after the outcome (leakage).
    """
    roles = infer_roles(df)
    stem = target.lower().split("_")[0]
    out = []
    for col, role in roles.items():
        if col == target or role in EXCLUDED_ROLES:
            continue
        if len(stem) >= 3 and stem in col.lower().split("_"):
            continue
        out.append(col)
    return out


def make_target(s: pd.Series, positive: str | None = None) -> pd.Series:
    """0/1 target (nullable). With `positive`, that value is 1 and all others 0 (one vs rest)."""
    if positive is None:
        mapped = to_binary(s)
        if mapped.notna().sum() < 0.9 * s.notna().sum():
            guess = positive_label_guess(s)
            if guess is None:
                raise ModelError(f"Choose which value of '{s.name}' counts as positive.")
            mapped = to_binary(s, positive=guess)
    else:
        mapped = to_binary(s, positive=positive)
    return mapped.astype("Int64")


def _split_types(X: pd.DataFrame) -> tuple[list[str], list[str]]:
    numeric = [
        c
        for c in X.columns
        if pd.api.types.is_numeric_dtype(X[c]) and not pd.api.types.is_bool_dtype(X[c])
    ]
    return numeric, [c for c in X.columns if c not in numeric]


def _prepare(X: pd.DataFrame, categorical: list[str]) -> pd.DataFrame:
    """Categorical columns as plain objects with np.nan for missing (what scikit-learn expects).

    Infinite numbers become missing too, so one bad cell can't stop training.
    """
    X = X.copy()
    for c in X.columns:
        if c not in categorical:
            X[c] = X[c].replace([np.inf, -np.inf], np.nan)
    for c in categorical:
        col = X[c].astype(object)
        X[c] = col.where(pd.notna(col), np.nan).map(lambda v: v if v is np.nan else str(v))
    return X


def _preprocessor(numeric: list[str], categorical: list[str]) -> ColumnTransformer:
    return ColumnTransformer(
        [
            (
                "num",
                Pipeline(
                    [("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
                ),
                numeric,
            ),
            (
                "cat",
                Pipeline(
                    [
                        ("impute", SimpleImputer(strategy="most_frequent")),
                        (
                            "onehot",
                            OneHotEncoder(
                                handle_unknown="infrequent_if_exist",
                                min_frequency=5,
                                max_categories=20,
                                sparse_output=False,
                                feature_name_combiner=lambda f, c: f"{f}{SEP}{c}",
                            ),
                        ),
                    ]
                ),
                categorical,
            ),
        ],
        verbose_feature_names_out=False,
    )


def train_baselines(
    df: pd.DataFrame,
    target: str,
    features: list[str],
    positive: str | None = None,
    seed: int = 42,
) -> ModelRun:
    """Train logistic regression and gradient boosting on a stratified 75/25 split."""
    if not features:
        raise ModelError("Pick at least one column to learn from.")
    y_all = make_target(df[target], positive)
    keep = y_all.notna()
    X, y = df.loc[keep, features], y_all[keep].astype(int)
    if len(y) < MIN_ROWS:
        raise ModelError(f"Only {len(y)} rows have a known '{target}'; need at least {MIN_ROWS}.")
    counts = y.value_counts()
    if len(counts) < 2 or counts.min() < 5:
        raise ModelError(
            f"'{target}' needs at least 5 positive and 5 negative rows to train a model."
        )

    blank = [c for c in X.columns if X[c].isna().all()]
    if len(blank) == len(X.columns):
        raise ModelError("The chosen columns are all blank. Pick columns that have values.")
    X = X.drop(columns=blank)
    numeric, categorical = _split_types(X)
    X = _prepare(X, categorical)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, stratify=y, random_state=seed
    )

    estimators = {
        LOGISTIC: LogisticRegression(max_iter=1000, class_weight="balanced"),
        BOOSTING: HistGradientBoostingClassifier(random_state=seed),
    }
    models, metrics, proba, names_out = {}, {}, {}, {}
    for name, est in estimators.items():
        pipe = Pipeline([("prep", _preprocessor(numeric, categorical)), ("model", est)])
        try:
            pipe.fit(X_train, y_train)
        except ValueError as exc:  # odd data scikit-learn rejects: say so, don't crash
            raise ModelError(f"Couldn't train on these columns: {exc}") from exc
        p = pipe.predict_proba(X_test)[:, 1]
        pred = (p >= 0.5).astype(int)
        models[name] = pipe
        proba[name] = p
        names_out[name] = list(pipe[:-1].get_feature_names_out())
        metrics[name] = {
            "roc_auc": float(roc_auc_score(y_test, p)),
            "recall": float(recall_score(y_test, pred, zero_division=0)),
            "precision": float(precision_score(y_test, pred, zero_division=0)),
            "accuracy": float(accuracy_score(y_test, pred)),
            "n_test": int(len(y_test)),
        }
    return ModelRun(
        target=target,
        positive=positive,
        features=list(X.columns),  # blank columns were dropped
        models=models,
        metrics=metrics,
        X_test=X_test,
        y_test=y_test,
        proba=proba,
        feature_names_out=names_out,
        X_train=X_train,
        categorical=categorical,
    )


def confusion_at(y_true: pd.Series, proba: np.ndarray, threshold: float) -> dict:
    """Counts of true/false positives/negatives at a chosen threshold."""
    y = np.asarray(y_true).astype(int)
    pred = (np.asarray(proba) >= threshold).astype(int)
    return {
        "tp": int(((pred == 1) & (y == 1)).sum()),
        "fp": int(((pred == 1) & (y == 0)).sum()),
        "fn": int(((pred == 0) & (y == 1)).sum()),
        "tn": int(((pred == 0) & (y == 0)).sum()),
    }


def _shap_for(run: ModelRun, model_name: str, rows: pd.DataFrame) -> tuple[np.ndarray, list[str]]:
    pipe = run.models[model_name]
    prep, est = pipe[:-1], pipe[-1]
    Xt = prep.transform(rows)
    if isinstance(est, LogisticRegression):
        background = run.X_train.sample(min(100, len(run.X_train)), random_state=0)
        explainer = shap.LinearExplainer(est, prep.transform(background))
    else:
        explainer = shap.TreeExplainer(est)
    values = np.asarray(cast(Any, explainer(Xt)).values)
    if values.ndim == 3:  # some explainers return one slice per class
        values = values[:, :, -1]

    # Sum one-hot children back into the original column, so reasons name real columns.
    origin = [name.split(SEP)[0] for name in run.feature_names_out[model_name]]
    columns = [c for c in run.features if c in set(origin)]
    summed = np.column_stack(
        [values[:, [i for i, o in enumerate(origin) if o == c]].sum(axis=1) for c in columns]
    )
    return summed, columns


def shap_values(
    run: ModelRun, model_name: str, max_rows: int = 300
) -> tuple[np.ndarray, list[str], pd.DataFrame]:
    """SHAP values per original column for up to `max_rows` test rows."""
    rows = run.X_test.head(max_rows)
    values, columns = _shap_for(run, model_name, rows)
    return values, columns, rows


def _display(value: object) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "missing"
    if isinstance(value, (float, np.floating)):
        return f"{value:.4g}"
    return str(value)


def reasons_for_row(run: ModelRun, model_name: str, row_idx: int, top_k: int = 3) -> list[str]:
    """Plain-language reasons for one test row, e.g. 'missed_appointments = 4 raised the ...'."""
    row = run.X_test.iloc[[row_idx]]
    values, columns = _shap_for(run, model_name, row)
    contrib = values[0]
    order = np.argsort(-np.abs(contrib))[:top_k]
    reasons = []
    for i in order:
        if reasons and contrib[i] == 0:
            break
        direction = "raised" if contrib[i] >= 0 else "lowered"
        col = columns[i]
        reasons.append(f"{col} = {_display(row.iloc[0][col])} {direction} the predicted chance")
    return reasons


def fairness_table(
    run: ModelRun, model_name: str, group: pd.Series, threshold: float
) -> pd.DataFrame:
    """Recall and selection rate per group at `threshold` (test rows only)."""
    g = group.reindex(run.X_test.index).astype(object).fillna("missing").astype(str)
    pred = (run.proba[model_name] >= threshold).astype(int)
    frame = MetricFrame(
        metrics={
            "n": count,
            "recall": partial(recall_score, zero_division=np.nan),
            "selection_rate": selection_rate,
        },
        y_true=run.y_test.to_numpy(),
        y_pred=pred,
        sensitive_features=g.to_numpy(),
    )
    out = frame.by_group.reset_index()
    out.columns = ["group", "n", "recall", "selection_rate"]
    out["n"] = out["n"].astype(int)
    return out
