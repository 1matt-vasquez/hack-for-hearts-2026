"""Silver: did point-of-care testing make a difference, and which data needs a second look?
No Streamlit imports.

The comparison is month by month: communities where point-of-care testing was live against
communities in the trial that did not have it yet, in the same calendar month. That takes out
the season and anything else that changed for everyone. Uncertainty comes from re-sampling
whole communities (a cluster bootstrap), because tests within a community are not independent.
Flags compare a community with its own history, or a clinic with the program-wide standard.
Nothing ranks communities.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from app.core.insights import wilson

FAILED = {"Invalid", "Indeterminate", "Aborted"}


def community_months(tests: pd.DataFrame) -> pd.DataFrame:
    """One row per community per month across the whole data period, empty months as zeros."""
    d = tests.dropna(subset=["visit_date"]).copy()
    d["month"] = d["visit_date"].dt.to_period("M").dt.to_timestamp()
    d["pos"] = d["result"] == "Positive"
    d["pos_same_day"] = d["pos"] & (d["days_to_treatment"] == 0)
    d["pos_untreated"] = d["pos"] & (d["treated"] != "Yes")
    g = (
        d.groupby(["community_id", "month"])
        .agg(
            tests=("pos", "size"),
            positives=("pos", "sum"),
            pos_same_day=("pos_same_day", "sum"),
            pos_untreated=("pos_untreated", "sum"),
        )
        .reset_index()
    )
    months = pd.date_range(d["month"].min(), d["month"].max(), freq="MS")
    grid = pd.MultiIndex.from_product(
        [sorted(d["community_id"].unique()), months], names=["community_id", "month"]
    ).to_frame(index=False)
    cm = grid.merge(g, on=["community_id", "month"], how="left").fillna(
        {"tests": 0, "positives": 0, "pos_same_day": 0, "pos_untreated": 0}
    )
    for col in ("tests", "positives", "pos_same_day", "pos_untreated"):
        cm[col] = cm[col].astype(int)
    info = d.groupby("community_id").agg(
        community=("community", "first"), poct_start=("poct_start", "first")
    )
    cm = cm.merge(info, on="community_id", how="left")
    start_month = pd.to_datetime(cm["poct_start"]).dt.to_period("M").dt.to_timestamp()
    cm["ever"] = start_month.notna()
    cm["live"] = cm["ever"] & (cm["month"] >= start_month)
    cm["poct_start"] = start_month
    return cm


def _monthly_gap(cm: pd.DataFrame, min_pos: int, col: str = "pos_same_day") -> tuple[float, int]:
    """Weighted mean over months of (live share - not-yet-live share) of `col` among positives."""
    g = cm.groupby(["month", "live"])[["positives", col]].sum().unstack("live")
    if (True not in g["positives"].columns) or (False not in g["positives"].columns):
        return float("nan"), 0
    pos_l, pos_c = g["positives"][True], g["positives"][False]
    ok = (pos_l >= min_pos) & (pos_c >= min_pos)
    if not ok.any():
        return float("nan"), 0
    gap = g[col][True][ok] / pos_l[ok] - g[col][False][ok] / pos_c[ok]
    return float(np.average(gap, weights=pos_l[ok])), int(ok.sum())


def did_same_day(
    cm: pd.DataFrame,
    min_pos: int = 10,
    n_boot: int = 300,
    seed: int = 1,
    col: str = "pos_same_day",
) -> dict[str, float]:
    """Difference in a share of positives (default: treated the same day; `col` picks another,
    e.g. "pos_untreated"), live vs not-yet-live, same months.

    Returns effect (as a share, e.g. 0.3 = 30 points), a 95% interval from re-sampling
    communities, the number of months compared, and plain before/after shares for context.
    """
    effect, months = _monthly_gap(cm, min_pos, col)
    rng = np.random.default_rng(seed)
    comms = cm["community_id"].unique()
    by_comm = {c: df for c, df in cm.groupby("community_id")}
    boots = []
    for _ in range(n_boot):
        pick = rng.choice(comms, size=len(comms), replace=True)
        sample = pd.concat([by_comm[c].assign(community_id=f"{c}#{i}") for i, c in enumerate(pick)])
        b, _ = _monthly_gap(sample, min_pos, col)
        if not np.isnan(b):
            boots.append(b)
    low, high = np.percentile(boots, [2.5, 97.5]) if boots else (np.nan, np.nan)

    def share(mask: pd.Series) -> float:
        pos = cm.loc[mask, "positives"].sum()
        return float(cm.loc[mask, col].sum() / pos) if pos else float("nan")

    return {
        "effect": effect,
        "low": float(low),
        "high": float(high),
        "months": months,
        "live_share": share(cm["live"]),
        "before_share": share(cm["ever"] & ~cm["live"]),
        "never_share": share(~cm["ever"]),
    }


def event_study(cm: pd.DataFrame, window: int = 12) -> pd.DataFrame:
    """Same-day treatment share by months since point-of-care started (started communities)."""
    s = cm[cm["ever"]].copy()
    s["months_since_start"] = (s["month"].dt.year - s["poct_start"].dt.year) * 12 + (
        s["month"].dt.month - s["poct_start"].dt.month
    )
    s = s[s["months_since_start"].between(-window, window)]
    out = s.groupby("months_since_start")[["positives", "pos_same_day"]].sum().reset_index()
    out["same_day_share"] = out["pos_same_day"] / out["positives"].where(out["positives"] > 0)
    return out


def arf_after_positives(tests: pd.DataFrame, arf: pd.DataFrame) -> pd.DataFrame:
    """ARF episodes that followed a positive Strep A test, per 1,000 positives, live or not."""
    pos = tests[tests["result"] == "Positive"].copy()
    linked = set(arf["preceding_gas_visit_id"].dropna())
    pos["arf_after"] = pos["visit_id"].isin(linked)
    live = pos["poct_live"] == "Yes" if "poct_live" in pos else pos["test_type"].eq("Point-of-care")
    pos["group"] = np.where(live, "Point-of-care live", "Before or without point-of-care")
    g = pos.groupby("group").agg(positives=("arf_after", "size"), arf_after=("arf_after", "sum"))
    g = g.reset_index()
    bounds = [wilson(int(k), int(n)) for k, n in zip(g["arf_after"], g["positives"], strict=True)]
    g["per_1000"] = g["arf_after"] / g["positives"] * 1000
    g["low"] = [b[0] * 1000 for b in bounds]
    g["high"] = [b[1] * 1000 for b in bounds]
    return g


def quiet_flags(
    cm: pd.DataFrame, history: int = 6, ratio: float = 1 / 3, min_usual: float = 6
) -> pd.DataFrame:
    """Months where a community tested far less than its own usual, or not at all.

    Usual = median of the community's last `history` months that had any tests, so a run of
    empty months does not drag the usual down and hide itself.
    """
    rows = []
    for _, c in cm.sort_values("month").groupby("community_id"):
        tests = c["tests"].tolist()
        for pos, i in enumerate(c.index):
            prior = [t for t in tests[:pos] if t > 0][-history:]
            if len(prior) < 3:
                continue
            usual = float(np.median(prior))
            now = tests[pos]
            if now == 0 and usual >= 2:
                rule = "No tests at all this month, though this community usually runs some"
            elif usual >= min_usual and now < ratio * usual:
                rule = "Tests fell below a third of this community's usual month"
            else:
                continue
            rows.append(
                {
                    "community": c.at[i, "community"],
                    "month": c.at[i, "month"],
                    "rule": rule,
                    "value": int(now),
                    "expected": usual,
                }
            )
    out = pd.DataFrame(rows, columns=["community", "month", "rule", "value", "expected"])
    return out.sort_values(["month", "community"]).reset_index(drop=True)


def trust_flags(tests: pd.DataFrame, runs: pd.DataFrame | None = None) -> pd.DataFrame:
    """Analysers and communities whose problem rate is clearly above the program's own rate.

    "Clearly" means the 95% interval sits wholly above the overall rate, so small numbers
    are never flagged on noise alone.
    """
    rows = []
    if runs is not None and {"device_serial", "interpretation"} <= set(runs.columns):
        r = runs.assign(failed=runs["interpretation"].isin(FAILED))
        overall = r["failed"].mean()
        names = runs.get("clinic_name", runs["device_serial"])
        r = r.assign(where=names.astype(str) + " (analyser " + runs["device_serial"] + ")")
        for where, g in r.groupby("where"):
            n, k = len(g), int(g["failed"].sum())
            low, _ = wilson(k, n)
            if low > overall:
                rows.append(
                    {
                        "where": where,
                        "rule": "This analyser fails runs more often than the program's analysers "
                        "overall (invalid, indeterminate or aborted)",
                        "value": k / n,
                        "expected": overall,
                        "count": f"{k} of {n} runs",
                    }
                )
    if "collected_to_protocol" in tests:
        t = tests.assign(off=tests["collected_to_protocol"] == "No")
        overall = t["off"].mean()
        for where, g in t.groupby("community"):
            n, k = len(g), int(g["off"].sum())
            low, _ = wilson(k, n)
            if low > overall:
                rows.append(
                    {
                        "where": where,
                        "rule": "Swabs here are collected off protocol more often than across "
                        "the program",
                        "value": k / n,
                        "expected": overall,
                        "count": f"{k} of {n} swabs",
                    }
                )
    cols = ["where", "rule", "value", "expected", "count"]
    return pd.DataFrame(rows, columns=cols).sort_values("where").reset_index(drop=True)
