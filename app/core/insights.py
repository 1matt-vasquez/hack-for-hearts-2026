"""Where/when rates, hotspots and test-agreement metrics. No Streamlit imports here."""

from __future__ import annotations

import math

import pandas as pd

from app.core.data import parse_dates, positive_label_guess, to_binary

Metric = tuple[float, float, float] | None
PERIODS = {"MS": "M", "M": "M", "W": "W", "D": "D", "QS": "Q", "Q": "Q"}


def outcome_as_bool(s: pd.Series, positive: str | None = None) -> pd.Series:
    """A yes/no view of any outcome column. Raises ValueError if 'positive' can't be worked out."""
    if positive is not None:
        return to_binary(s, positive=positive)
    mapped = to_binary(s)
    if s.notna().sum() and mapped.notna().sum() >= 0.9 * s.notna().sum():
        return mapped
    guess = positive_label_guess(s)
    if guess is None:
        raise ValueError(f"Choose which value of '{s.name}' counts as positive.")
    return to_binary(s, positive=guess)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score 95% interval for a proportion k/n."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def rate_by_group(
    df: pd.DataFrame, group: str, outcome: str, positive: str | None = None, min_n: int = 10
) -> pd.DataFrame:
    """Positive rate per group with 95% intervals.

    Flagged = at least `min_n` tests and the interval sits clearly above the overall rate.
    """
    o = outcome_as_bool(df[outcome], positive)
    d = pd.DataFrame({"group": df[group].astype("string"), "o": o}).dropna()
    g = d.groupby("group", sort=False)["o"].agg(n="size", positives="sum").reset_index()
    g["positives"] = g["positives"].astype(int)
    g["rate"] = g["positives"] / g["n"]
    bounds = [wilson(k, n) for k, n in zip(g["positives"], g["n"], strict=True)]
    g["rate_low"] = [b[0] for b in bounds]
    g["rate_high"] = [b[1] for b in bounds]
    overall = g["positives"].sum() / g["n"].sum() if g["n"].sum() else 0.0
    g["flagged"] = (g["n"] >= min_n) & (g["rate_low"] > overall)
    return g.sort_values("rate", ascending=False, kind="stable").reset_index(drop=True)


def hotspots(
    rates: pd.DataFrame, overall_rate: float, ratio: float = 1.5, min_n: int = 10
) -> pd.DataFrame:
    """Groups clearly above the overall rate, or at least `ratio` times it with enough tests."""
    if overall_rate <= 0:  # nothing positive anywhere: no hotspots
        return rates.iloc[0:0]
    high = (rates["rate"] >= ratio * overall_rate) & (rates["n"] >= min_n)
    return rates[rates["flagged"] | high].reset_index(drop=True)


def trend(
    df: pd.DataFrame,
    date: str | None,
    outcome: str,
    positive: str | None = None,
    freq: str = "MS",
) -> pd.DataFrame | None:
    """Tests and positive rate per period, or None when there's no usable date column."""
    if date is None:
        return None
    dates = parse_dates(df[date])
    if dates.notna().mean() < 0.5:
        return None
    o = outcome_as_bool(df[outcome], positive)
    d = pd.DataFrame({"date": dates, "o": o}).dropna()
    if d.empty:
        return None
    d["period"] = d["date"].dt.to_period(PERIODS.get(freq, "M")).dt.to_timestamp()
    t = d.groupby("period")["o"].agg(n="size", positives="sum").reset_index()
    t["positives"] = t["positives"].astype(int)
    t["rate"] = t["positives"] / t["n"]
    return t[["period", "n", "positives", "rate"]]


def _metric(k: int, n: int) -> Metric:
    if n == 0:
        return None
    low, high = wilson(k, n)
    return (k / n, low, high)


def agreement(
    df: pd.DataFrame,
    quick: str,
    reference: str,
    positive_quick: str | None = None,
    positive_ref: str | None = None,
) -> dict:
    """2x2 comparison of a quick test against a reference.

    Rows missing either result are skipped.
    """
    q = outcome_as_bool(df[quick], positive_quick)
    r = outcome_as_bool(df[reference], positive_ref)
    both = q.notna() & r.notna()
    q, r = q[both].astype(bool), r[both].astype(bool)
    tp = int((q & r).sum())
    fp = int((q & ~r).sum())
    fn = int((~q & r).sum())
    tn = int((~q & ~r).sum())
    n = tp + fp + fn + tn
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "n": n,
        "sensitivity": _metric(tp, tp + fn),
        "specificity": _metric(tn, tn + fp),
        "ppv": _metric(tp, tp + fp),
        "npv": _metric(tn, tn + fn),
        "agreement": _metric(tp + tn, n),
    }
