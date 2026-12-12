"""Heat map data: Strep A positives per community per month, each place's own usual, and a
simple prediction for the next months. No Streamlit imports.

The prediction is deliberately plain so a person can check it: for each community, the
average for that calendar month in earlier years (its own season), scaled by how busy the
last three months were compared with the same months before. `backtest` measures how well
that would have worked on months we already know.
"""

from __future__ import annotations

from typing import cast

import numpy as np
import pandas as pd


def season_index(cm: pd.DataFrame) -> dict[int, float]:
    """How busy each calendar month is compared with an average month, across all communities
    (1.2 = 20% more positives than usual). Pooled because each community alone is too small."""
    by_month = cm.groupby(cm["month"].dt.month)["positives"].mean()
    overall = float(cm["positives"].mean())
    if overall <= 0:
        return dict.fromkeys(range(1, 13), 1.0)
    return {m: float(by_month.get(m, overall) / overall) for m in range(1, 13)}


def _predict_one(
    c: pd.DataFrame, months: list[pd.Timestamp], index: dict[int, float]
) -> list[float]:
    """This community's own level (its last 12 months, season taken out) times the season."""
    recent = c.sort_values("month").tail(12)
    if recent.empty:
        return [0.0 for _ in months]
    deseason = recent["positives"] / recent["month"].dt.month.map(index).clip(lower=0.1)
    level = float(deseason.mean())
    return [max(0.0, level * index[m.month]) for m in months]


def predict_positives(cm: pd.DataFrame, horizon: int = 3) -> pd.DataFrame:
    """Expected positives per community for the `horizon` months after the data ends."""
    last = cm["month"].max()
    months = [last + pd.DateOffset(months=i) for i in range(1, horizon + 1)]
    index = season_index(cm)
    rows = []
    for comm, c in cm.groupby("community_id"):
        for m, e in zip(months, _predict_one(c, months, index), strict=True):
            rows.append({"community_id": comm, "month": pd.Timestamp(m), "expected": e})
    return pd.DataFrame(rows)


def heat_points(
    cm: pd.DataFrame, month: pd.Timestamp, prediction: pd.DataFrame | None = None
) -> pd.DataFrame:
    """One point per community for `month`: positives (actual or predicted), its own usual
    (average of the 12 months before), and how far above that usual it is (never negative)."""
    info = cm.groupby("community_id").agg(
        community=("community", "first"), lat=("lat", "first"), lon=("lon", "first")
    )
    rows = []
    for comm, c in cm.groupby("community_id"):
        before = c[c["month"] < month].sort_values("month").tail(12)["positives"]
        usual = float(before.mean()) if len(before) else float("nan")
        hit = c[c["month"] == month]
        if len(hit):
            value, predicted = float(hit["positives"].iloc[0]), False
        elif prediction is not None:
            p = prediction[(prediction["community_id"] == comm) & (prediction["month"] == month)]
            if p.empty:
                continue
            value, predicted = float(p["expected"].iloc[0]), True
            # the usual for a future month: the 12 months before the data ended
            usual = float(c.sort_values("month").tail(12)["positives"].mean())
        else:
            continue
        rows.append(
            {
                "community_id": comm,
                "value": value,
                "usual": usual,
                "above_usual": max(0.0, value - usual) if np.isfinite(usual) else 0.0,
                "predicted": predicted,
            }
        )
    out = pd.DataFrame(rows).merge(info, left_on="community_id", right_index=True)
    return out.dropna(subset=["lat", "lon"]).reset_index(drop=True)


def backtest(cm: pd.DataFrame, cutoff: pd.Timestamp, horizon: int = 3) -> dict:
    """Predict the `horizon` months from `cutoff` using only earlier data; compare with what
    happened. Errors are mean absolute differences in positives per community-month, for the
    model and for a simple guess (each place's average over its last 12 months)."""
    months = [cutoff + pd.DateOffset(months=i) for i in range(horizon)]
    index = season_index(cm[cm["month"] < cutoff])
    model_err, naive_err = [], []
    for _, c in cm.groupby("community_id"):
        past = pd.DataFrame(c[c["month"] < cutoff])
        if len(past) < 12:
            continue
        guess = _predict_one(past, [cast(pd.Timestamp, pd.Timestamp(m)) for m in months], index)
        naive = float(past.sort_values("month").tail(12)["positives"].mean())
        for m, g in zip(months, guess, strict=True):
            actual = c[c["month"] == m]["positives"]
            if len(actual):
                model_err.append(abs(g - float(actual.iloc[0])))
                naive_err.append(abs(naive - float(actual.iloc[0])))
    return {
        "cutoff": cutoff,
        "months": horizon,
        "model_error": float(np.mean(model_err)) if model_err else float("nan"),
        "naive_error": float(np.mean(naive_err)) if naive_err else float("nan"),
        "n": len(model_err),
    }
