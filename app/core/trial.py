"""The organisers' synthetic Strep A trial: join, clean and summarise. No Streamlit imports.

One row per test (`trial_tests`), monthly figures (`monthly_summary`), a plain-English read-out
(`readout`) and the data problems a health service should know about (`data_checks`).
Ground rules: figures describe the service; nothing here scores people or ranks communities.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

TRIAL_TABLES = ("gas_tests", "gas_visits", "communities")
DETECTED = "Strep A detected"
NOT_DETECTED = "Strep A not detected"
VALID = {DETECTED: "Positive", NOT_DETECTED: "Negative"}
TEST_TYPES = {"PoCT": "Point-of-care", "Laboratory culture": "Lab culture"}


def is_trial(tables: dict[str, pd.DataFrame]) -> bool:
    return all(name in tables for name in TRIAL_TABLES)


def final_result(tests: pd.DataFrame) -> pd.Series:
    """Positive / Negative / NA, per the data README.

    The repeat result if there is one, else the first; if neither is valid, the lab culture
    of the same sample.
    """
    repeat = tests.get("result_2_if_repeat", pd.Series(pd.NA, index=tests.index))
    first = repeat.where(repeat.notna(), tests["result_1"]).map(VALID)
    lab = tests.get("lab_culture_result", pd.Series(pd.NA, index=tests.index)).map(VALID)
    return first.where(first.notna(), lab).astype("string")


def _yes_no(flag: pd.Series) -> pd.Series:
    return flag.map({True: "Yes", False: "No"}).astype("string")


def trial_tests(tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """One row per Strep A test, with its visit, place, result and treatment."""
    tests = tables["gas_tests"]
    visits = tables["gas_visits"][["visit_id", "community_id", "visit_date"]]
    comm = tables["communities"]
    out = tests[["test_id", "visit_id"]].merge(visits, on="visit_id", how="left")
    out["visit_date"] = pd.to_datetime(out["visit_date"], errors="coerce")

    place_cols = [
        c for c in ("community_id", "community_name", "region_id", "lat", "lon") if c in comm
    ]
    out = out.merge(comm[place_cols], on="community_id", how="left")
    out["community"] = out.get("community_name", out["community_id"])
    if "regions" in tables and "region_id" in out:
        regions = tables["regions"][["region_id", "health_region"]]
        out = out.merge(regions, on="region_id", how="left").rename(
            columns={"health_region": "region"}
        )
    elif "region_id" in out:
        out["region"] = out["region_id"]

    out["test_type"] = tests["test_type"].map(TEST_TYPES).fillna(tests["test_type"]).values
    out["result"] = final_result(tests).values
    out["result_turnaround_hours"] = tests.get("result_turnaround_hours")
    if "collected_according_to_protocol" in tests:
        out["collected_to_protocol"] = tests["collected_according_to_protocol"].values
    out["first_run_failed"] = _yes_no(
        (tests["test_type"] == "PoCT") & ~tests["result_1"].isin(list(VALID))
    ).values

    start = pd.to_datetime(
        out["community_id"].map(comm.set_index("community_id")["poct_start_date"]), errors="coerce"
    )
    out["poct_live"] = _yes_no(start.notna() & (out["visit_date"] >= start))
    out["poct_start"] = start

    if "gas_treatment" in tables:
        tr = tables["gas_treatment"].rename(columns={"treated_for_gas_skin_infection": "treated"})
        keep = [c for c in ("visit_id", "treated", "days_to_treatment") if c in tr]
        out = out.merge(tr[keep], on="visit_id", how="left")
    return out.drop(columns=["community_name"], errors="ignore")


def monthly_summary(tests: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    """Per month (and per `by`): tests, valid results, positives, positivity and treatment."""
    d = tests.dropna(subset=["visit_date"]).copy()
    d["month"] = d["visit_date"].dt.to_period("M").dt.to_timestamp()
    d["valid"] = d["result"].notna()
    d["pos"] = d["result"] == "Positive"
    has_tr = "treated" in d
    d["pos_treated"] = d["pos"] & (d["treated"] == "Yes") if has_tr else False
    d["pos_same_day"] = d["pos"] & (d.get("days_to_treatment") == 0) if has_tr else False
    d["pos_days"] = d["days_to_treatment"].where(d["pos"]) if has_tr else pd.NA

    keys = ["month"] + ([by] if by else [])
    g = d.groupby(keys, sort=True)
    out = g.agg(
        tests=("result", "size"),
        valid=("valid", "sum"),
        positives=("pos", "sum"),
        pos_treated=("pos_treated", "sum"),
        pos_same_day=("pos_same_day", "sum"),
        median_turnaround_hours=("result_turnaround_hours", "median"),
    ).reset_index()
    out["median_days_to_treatment"] = g["pos_days"].median().values if has_tr else pd.NA
    for col in ("valid", "positives", "pos_treated", "pos_same_day"):
        out[col] = out[col].astype(int)
    out["positivity"] = out["positives"] / out["valid"].where(out["valid"] > 0)
    pos = out["positives"].where(out["positives"] > 0)
    out["treated_share"] = out["pos_treated"] / pos
    out["same_day_share"] = out["pos_same_day"] / pos
    # A month is complete only if the data runs to its last day (the data ends mid-December).
    out["complete"] = out["month"] + pd.offsets.MonthEnd(0) <= d["visit_date"].max().normalize()
    return out


def _pct(x: float) -> str:
    return "n/a" if pd.isna(x) else f"{x:.0%}"


def readout(summary: pd.DataFrame, place: str, min_n: int = 20) -> str:
    """Three or four plain sentences on the latest complete month, for a clinic manager."""
    if summary.empty:
        return f"No tests recorded for {place}."
    s = summary.sort_values("month")
    part = s[~s["complete"]] if "complete" in s else s.iloc[0:0]
    if len(part) and len(part) < len(s):
        s = s[s["complete"]]
    last = s.iloc[-1]
    month = last["month"].strftime("%B %Y")
    lines = [
        f"**{place}, {month}:** {int(last['tests'])} tests, {int(last['positives'])} positive."
    ]
    if last["valid"] < min_n:
        lines.append(
            f"That is too few tests (under {min_n}) to read a positive rate fairly, so look at "
            "the longer trend instead."
        )
    else:
        prev = s.iloc[-4:-1]
        prev_rate = prev["positives"].sum() / max(1, prev["valid"].sum()) if len(prev) else None
        line = f"{_pct(last['positivity'])} of usable results were positive"
        if prev_rate is not None and prev["valid"].sum() >= min_n:
            line += f" (the three months before: {_pct(prev_rate)})"
        lines.append(line + ".")
    untreated = int(last["positives"] - last["pos_treated"])
    if last["positives"] > 0:
        same_day = _pct(last["same_day_share"])
        lines.append(
            f"{same_day} of positive results were treated the same day; {untreated} positive "
            f"{'result was' if untreated == 1 else 'results were'} not treated, worth a check "
            "against the clinic's own records."
        )
    if len(part) and last["month"] < part["month"].max():
        unfinished = part["month"].max().strftime("%B %Y")
        lines.append(f"{unfinished} is not finished in this data, so it is left out.")
    lines.append("Synthetic data: an illustration of the tool, not a finding about any place.")
    return " ".join(lines)


def count_duplicate_hl7(path: Path) -> tuple[int, int]:
    """(messages, messages whose MSH-10 message ID was already seen) in an HL7 text file."""
    seen: set[str] = set()
    total = dupes = 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("MSH|"):
                fields = line.rstrip("\n").split("|")
                msg_id = fields[9] if len(fields) > 9 else ""
                total += 1
                dupes += msg_id in seen
                seen.add(msg_id)
    return total, dupes


def data_checks(
    tables: dict[str, pd.DataFrame], tests: pd.DataFrame, hl7: tuple[int, int] | None = None
) -> list[dict]:
    """The data problems worth telling a health service about, each with what we did."""
    checks = []
    if hl7 is not None:
        checks.append(
            {
                "check": "Analyser messages sent twice",
                "count": hl7[1],
                "why": f"{hl7[0]:,} messages in the analyser file; a resent message would "
                "double-count a test.",
                "handled": "Counted once (by message ID).",
            }
        )
    checks.append(
        {
            "check": "Point-of-care runs with no result first time",
            "count": int((tests["first_run_failed"] == "Yes").sum()),
            "why": "Invalid, indeterminate or aborted runs need a repeat and delay treatment.",
            "handled": "Used the repeat, or the lab culture of the same swab.",
        }
    )
    if "collected_to_protocol" in tests:
        checks.append(
            {
                "check": "Swabs not collected to protocol",
                "count": int((tests["collected_to_protocol"] == "No").sum()),
                "why": "Dry lesions, delays or wrong temperature can make results less reliable.",
                "handled": "Kept, and shown here so results can be read with care.",
            }
        )
    checks.append(
        {
            "check": "Tests with no usable result",
            "count": int(tests["result"].isna().sum()),
            "why": "No valid point-of-care or lab result was recorded.",
            "handled": "Left out of positive rates; still counted as tests done.",
        }
    )
    if "treated" in tests:
        untreated = (tests["result"] == "Positive") & (tests["treated"] != "Yes")
        checks.append(
            {
                "check": "Positive results with no treatment recorded",
                "count": int(untreated.sum()),
                "why": "Either a missed treatment or a missing record; both matter.",
                "handled": "Shown on the dashboard each month.",
            }
        )
    checks.append(
        {
            "check": "Lab and point-of-care turnaround mixed",
            "count": int((tests["test_type"] == "Lab culture").sum()),
            "why": "Lab culture takes days, point-of-care under two hours; one average hides both.",
            "handled": "Turnaround always shown separately by test type.",
        }
    )
    return checks
