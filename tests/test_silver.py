"""Silver: a fair before/after comparison, and flags for quiet sites and doubtful data.
Made-up tables only."""

import numpy as np
import pandas as pd
import pytest

from app.core.silver import (
    arf_after_positives,
    community_months,
    did_same_day,
    event_study,
    quiet_flags,
    trust_flags,
)


def _tests(seed: int = 0, effect: float = 0.4) -> pd.DataFrame:
    """Twelve communities over 24 months, like the real rollout: eight start point-of-care at
    staggered months, four never do (C, D, I, J). Same-day treatment of positives is 30%,
    plus `effect` once a community is live."""
    rng = np.random.default_rng(seed)
    rows = []
    months = pd.date_range("2023-01-01", periods=24, freq="MS")
    starts = {"A": 6, "B": 8, "C": None, "D": None, "E": 10, "F": 12}
    starts |= {"G": 14, "H": 16, "I": None, "J": None, "K": 18, "L": 12}
    for comm, k in starts.items():
        start = None if k is None else months[k]
        for m in months:
            live = start is not None and m >= start
            for _ in range(12):
                pos = rng.random() < 0.5
                same = pos and rng.random() < 0.3 + (effect if live else 0)
                rows.append(
                    {
                        "community_id": comm,
                        "community": f"Community {comm}",
                        "visit_date": m + pd.Timedelta(days=int(rng.integers(0, 27))),
                        "poct_start": start,
                        "result": "Positive" if pos else "Negative",
                        "treated": "Yes" if pos else "No",
                        "days_to_treatment": 0 if same else (3 if pos else np.nan),
                        "test_type": "Point-of-care" if live else "Lab culture",
                        "first_run_failed": "No",
                        "collected_to_protocol": "Yes",
                        "visit_id": f"V{len(rows)}",
                    }
                )
    return pd.DataFrame(rows)


def test_community_months_fills_empty_months():
    t = _tests()
    t = t[~((t["community_id"] == "C") & (t["visit_date"].dt.month == 6))]
    cm = community_months(t)
    c = cm[cm["community_id"] == "C"]
    assert len(c) == 24
    assert (c["tests"] == 0).sum() == 2  # June in both years
    assert set(cm.columns) >= {"month", "tests", "positives", "pos_same_day", "live", "ever"}


def test_did_finds_a_real_effect():
    res = did_same_day(community_months(_tests(effect=0.4)), n_boot=100)
    assert res["effect"] == pytest.approx(0.4, abs=0.1)
    assert res["low"] > 0.2
    assert res["months"] >= 10


def test_did_finds_nothing_when_there_is_nothing():
    res = did_same_day(community_months(_tests(effect=0.0)), n_boot=100)
    assert res["low"] < 0 < res["high"]


def test_event_study_centres_on_start():
    es = event_study(community_months(_tests()), window=6)
    assert es["months_since_start"].min() == -6 and es["months_since_start"].max() == 6
    before = es[es["months_since_start"] < 0]["same_day_share"].mean()
    after = es[es["months_since_start"] >= 0]["same_day_share"].mean()
    assert after - before > 0.25


def test_arf_after_positives_counts_links():
    t = _tests()
    linked = t[t["result"] == "Positive"]["visit_id"].iloc[[0, 1, -1]].tolist()
    arf = pd.DataFrame({"preceding_gas_visit_id": [*linked, None]})
    out = arf_after_positives(t, arf).set_index("group")
    assert out["arf_after"].sum() == 3
    assert set(out.columns) >= {"positives", "arf_after", "per_1000", "low", "high"}


def test_quiet_flags_against_own_history():
    t = _tests()
    # Community D almost stops testing in month 20.
    month20 = pd.Timestamp("2024-09-01")
    drop = (t["community_id"] == "D") & (
        t["visit_date"].dt.to_period("M") == month20.to_period("M")
    )
    t = t.drop(t[drop].index[2:])
    flags = quiet_flags(community_months(t))
    assert list(flags.columns) == ["community", "month", "rule", "value", "expected"]
    hit = flags[(flags["community"] == "Community D")]
    assert pd.Timestamp("2024-09-01") in set(hit["month"])
    assert len(flags) <= 3  # steady months are not flagged


def test_trust_flags_only_clear_outliers():
    rng = np.random.default_rng(3)
    n = 400
    runs = pd.DataFrame(
        {
            "device_serial": np.repeat(["D1", "D2", "D3", "D4"], n // 4),
            "clinic_name": np.repeat(["Clinic 1", "Clinic 2", "Clinic 3", "Clinic 4"], n // 4),
            "interpretation": np.where(rng.random(n) < 0.05, "Invalid", "Detected"),
        }
    )
    runs.loc[runs["device_serial"] == "D4", "interpretation"] = np.where(
        rng.random(n // 4) < 0.35, "Invalid", "Detected"
    )
    t = _tests()
    flags = trust_flags(t, runs)
    analyser = flags[flags["rule"].str.contains("analyser")]
    assert analyser["where"].tolist() == ["Clinic 4 (analyser D4)"]


def test_quiet_flags_catch_a_full_stop_at_a_small_community():
    t = _tests()
    # Community J tests about 3 a month, then stops for 3 months.
    j = t["community_id"] == "J"
    t = t.drop(t[j].index[3::4])  # keep about 9 of 12 a month... thin it to a small site
    t = t.drop(
        t[(t["community_id"] == "J")].groupby(t["visit_date"].dt.to_period("M")).head(6).index
    )
    stop = (t["community_id"] == "J") & t["visit_date"].between("2024-03-01", "2024-05-31")
    t = t[~stop]
    flags = quiet_flags(community_months(t))
    hit = flags[flags["community"] == "Community J"]
    assert {pd.Timestamp("2024-03-01"), pd.Timestamp("2024-04-01")} <= set(hit["month"])
    assert hit["rule"].str.contains("No tests").any()


def test_did_works_for_any_share_of_positives():
    """The same comparison for 'positives never treated' (pos_untreated)."""
    t = _tests(effect=0.0)
    rng = np.random.default_rng(9)
    live = t["poct_start"].notna() & (t["visit_date"] >= t["poct_start"])
    pos = t["result"] == "Positive"
    miss = pos & (rng.random(len(t)) < np.where(live, 0.05, 0.15))
    t.loc[miss, "treated"] = "No"
    res = did_same_day(community_months(t), n_boot=100, col="pos_untreated")
    assert res["effect"] == pytest.approx(-0.10, abs=0.05)
    assert res["high"] < 0
