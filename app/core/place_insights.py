"""One place's own story, for the map's slide-out panel. No Streamlit imports.

Everything is about the place against its own history over the last 12 complete months. Counts
under 5 show as "<5", rates need at least 20 tests and shares at least 5 positives, so small
places can't be over-read. Nothing here compares or ranks places.
"""

from __future__ import annotations

from typing import cast

import pandas as pd

MIN_TESTS_FOR_RATE = 20
MIN_POSITIVES_FOR_SHARE = 5
SMALL = 5


def _count(n: float) -> str:
    n = int(n)
    return "<5" if 0 < n < SMALL else f"{n:,}"


def _pct(x: float) -> str:
    return f"{x:.0%}"


def last_complete_month(tests: pd.DataFrame) -> pd.Timestamp:
    last_day = tests["visit_date"].max().normalize()
    month = last_day.to_period("M").to_timestamp()
    if month + pd.offsets.MonthEnd(0) > last_day:
        month -= pd.DateOffset(months=1)
    return cast(pd.Timestamp, pd.Timestamp(month))


def _story(d: pd.DataFrame, end: pd.Timestamp) -> tuple[list[list[str]], list[int], str]:
    month = d["visit_date"].dt.to_period("M").dt.to_timestamp()
    start12 = end - pd.DateOffset(months=11)
    last12 = d[(month >= start12) & (month <= end)]
    pos = last12["result"] == "Positive"
    valid = int(last12["result"].notna().sum())
    n_pos = int(pos.sum())
    rate = _pct(n_pos / valid) if valid >= MIN_TESTS_FOR_RATE else "too few tests"
    if n_pos >= MIN_POSITIVES_FOR_SHARE:
        same = _pct(float((last12.loc[pos, "days_to_treatment"] == 0).mean()))
    else:
        same = "too few positives"
    untreated = int((pos & (last12["treated"] != "Yes")).sum())
    stats = [
        ["Tests, last 12 months", _count(len(last12))],
        ["Positives, last 12 months", _count(n_pos)],
        ["Positive rate", rate],
        ["Positives treated same day", same],
        ["Positives not treated", _count(untreated)],
    ]
    months24 = pd.date_range(end - pd.DateOffset(months=23), end, freq="MS")
    by_month = d[d["result"] == "Positive"].groupby(month[d["result"] == "Positive"]).size()
    first = month.min()
    spark = [int(by_month.get(m, 0)) for m in months24 if m >= first]
    recent = sum(spark[-3:])
    year_ago = sum(int(by_month.get(m - pd.DateOffset(months=12), 0)) for m in months24[-3:])
    trend = (
        f"Positives in the last 3 months: {_count(recent)} "
        f"(same 3 months a year earlier: {_count(year_ago)})."
    )
    return stats, spark, trend


def community_insights(
    tests: pd.DataFrame, quiet: pd.DataFrame, end: pd.Timestamp | None = None
) -> dict[str, dict]:
    """community_id -> {stats: [[label, value]], spark: [monthly positives], note, trend}."""
    end = end if end is not None else last_complete_month(tests)
    out = {}
    for cid, d in tests.groupby("community_id"):
        stats, spark, trend = _story(d, end)
        name = d["community"].iloc[0]
        flagged = quiet[
            (quiet["community"] == name) & (quiet["month"] > end - pd.DateOffset(months=12))
        ]
        stats.append(["Quiet months flagged, last 12", str(len(flagged))])
        start = pd.to_datetime(d["poct_start"].iloc[0]) if "poct_start" in d else pd.NaT
        note = (
            f"Point-of-care testing since {start:%b %Y}."
            if pd.notna(start)
            else "Lab only: no point-of-care testing yet."
        )
        out[str(cid)] = {"stats": stats, "spark": spark, "note": note, "trend": trend}
    return out


def region_insights(tests: pd.DataFrame, end: pd.Timestamp | None = None) -> dict[str, dict]:
    """region name -> the same story for the whole region."""
    end = end if end is not None else last_complete_month(tests)
    out = {}
    for region, d in tests.groupby("region"):
        stats, spark, trend = _story(d, end)
        stats.insert(0, ["Communities", str(d["community_id"].nunique())])
        live = (
            d.groupby("community_id")["poct_start"].first().notna().sum()
            if "poct_start" in d
            else 0
        )
        note = f"{live} of {d['community_id'].nunique()} communities have point-of-care testing."
        out[str(region)] = {"stats": stats, "spark": spark, "note": note, "trend": trend}
    return out


def place_signals(
    tests: pd.DataFrame,
    cm: pd.DataFrame,
    prediction: pd.DataFrame,
    quiet: pd.DataFrame,
    trust: pd.DataFrame,
    end: pd.Timestamp | None = None,
) -> dict[str, list[str]]:
    """community_id -> plain reasons a health service might send support or check in.

    Each reason compares the place with its own history or the program standard. There is no
    score and no order of importance: a person reads the reasons and decides.
    """
    import math

    from app.core.heat import heat_points

    end = end if end is not None else last_complete_month(tests)
    out: dict[str, list[str]] = {str(c): [] for c in tests["community_id"].unique()}

    now = heat_points(cm, end)
    for _, r in now.iterrows():
        if r["value"] > r["usual"] + 2 * math.sqrt(max(r["usual"], 1)):
            out[str(r["community_id"])].append(
                f"Positives above its own usual in {end:%B}: {r['value']:.0f} "
                f"(usual {r['usual']:.0f})"
            )
    nxt = end + pd.DateOffset(months=1)
    ahead = heat_points(cm, cast(pd.Timestamp, pd.Timestamp(nxt)), prediction=prediction)
    for _, r in ahead.iterrows():
        if r["predicted"] and r["value"] >= r["usual"] * 1.25 and r["value"] - r["usual"] >= 1.5:
            out[str(r["community_id"])].append(
                f"Predicted to rise in {nxt:%B}: about {r['value']:.0f} positives "
                f"(usual {r['usual']:.0f})"
            )
    # the last month in the data may be unfinished: never call it quiet
    recent_quiet = quiet[(quiet["month"] > end - pd.DateOffset(months=3)) & (quiet["month"] <= end)]
    names = tests.groupby("community")["community_id"].first()
    for comm, g in recent_quiet.groupby("community"):
        months = ", ".join(f"{m:%b}" for m in sorted(g["month"]))
        out[str(names.get(comm, comm))].append(
            f"Testing went quiet ({months}): check staffing or supplies"
        )
    month = tests["visit_date"].dt.to_period("M").dt.to_timestamp()
    last3 = tests[(month > end - pd.DateOffset(months=3)) & (month <= end)]
    untreated = last3[(last3["result"] == "Positive") & (last3["treated"] != "Yes")]
    for cid, n in untreated.groupby("community_id").size().items():
        if n >= 3:
            out[str(cid)].append(f"{n} positives with no treatment recorded in the last 3 months")
    starts = tests.groupby("community_id")["poct_start"].first()
    for cid, start in starts.items():
        if pd.isna(start):
            out[str(cid)].append("No point-of-care testing yet: lab results take days")
    for where in trust["where"] if "where" in trust else []:
        cid = names.get(where)
        if cid is not None:
            out[str(cid)].append("Swabs taken off protocol more often than across the program")
    return out
