"""Insights for the map's slide-out panel: one place's own story, small numbers hidden."""

import pandas as pd

from app.core.place_insights import community_insights, region_insights


def _tests() -> pd.DataFrame:
    months = pd.date_range("2024-01-01", "2025-11-01", freq="MS")
    rows = []
    for comm, region, per_month in [("A", "NT Region A", 10), ("B", "NT Region A", 2)]:
        for m in months:
            for i in range(per_month):
                pos = i % 2 == 0
                rows.append(
                    {
                        "community_id": comm,
                        "community": f"Community {comm}",
                        "region": region,
                        "visit_date": m + pd.Timedelta(days=i),
                        "result": "Positive" if pos else "Negative",
                        "treated": "Yes" if pos else "No",
                        "days_to_treatment": 0 if pos else None,
                        "poct_start": pd.Timestamp("2024-06-01") if comm == "A" else pd.NaT,
                        "collected_to_protocol": "Yes",
                    }
                )
    return pd.DataFrame(rows)


END = pd.Timestamp("2025-11-01")  # last complete month in the fixture


def test_community_insights_numbers_and_sparkline():
    out = community_insights(_tests(), quiet=pd.DataFrame(columns=["community", "month"]), end=END)
    a = out["A"]
    stats = dict(a["stats"])
    assert stats["Tests, last 12 months"] == "120"
    assert stats["Positive rate"] == "50%"
    assert stats["Positives treated same day"] == "100%"
    assert "Jun 2024" in a["note"]  # point-of-care start
    assert len(a["spark"]) == 23 and max(a["spark"]) == 5


def test_small_places_hide_small_numbers():
    out = community_insights(_tests(), quiet=pd.DataFrame(columns=["community", "month"]))
    b = dict(out["B"]["stats"])
    assert b["Positives, last 12 months"] == "12"
    assert "Lab only" in out["B"]["note"]
    tiny = _tests()
    tiny = tiny[(tiny["community_id"] == "B") & (tiny["visit_date"] >= "2025-10-01")]
    t = dict(
        community_insights(tiny, quiet=pd.DataFrame(columns=["community", "month"]))["B"]["stats"]
    )
    assert t["Positives, last 12 months"] == "<5"
    assert t["Positive rate"] == "too few tests"


def test_quiet_months_counted():
    quiet = pd.DataFrame({"community": ["Community B"], "month": [pd.Timestamp("2025-09-01")]})
    out = community_insights(_tests(), quiet=quiet)
    assert dict(out["B"]["stats"])["Quiet months flagged, last 12"] == "1"


def test_region_insights_add_up():
    out = region_insights(_tests())
    r = dict(out["NT Region A"]["stats"])
    assert r["Communities"] == "2"
    assert r["Tests, last 12 months"] == "144"


def test_place_signals_give_plain_reasons():
    from app.core.place_insights import place_signals
    from app.core.silver import community_months

    t = _tests()
    t["lat"], t["lon"] = -12.0, 130.0
    cm = community_months(t).merge(t.groupby("community_id")[["lat", "lon"]].first().reset_index())
    pred = pd.DataFrame(
        {"community_id": ["A", "B"], "month": pd.Timestamp("2025-12-01"), "expected": [5.0, 6.0]}
    )
    out = place_signals(
        t,
        cm,
        pred,
        pd.DataFrame(columns=["community", "month"]),
        pd.DataFrame(columns=["where"]),
        end=END,
    )
    assert any("No point-of-care testing yet" in s for s in out["B"])
    assert any("Predicted to rise" in s for s in out["B"])  # 6 expected vs usual 1
    assert not any("Predicted to rise" in s for s in out["A"])  # 5 expected vs usual 5
