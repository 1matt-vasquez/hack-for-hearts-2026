"""Heat map data: positives per community per month, each place's own usual, and a prediction.
Made-up tables only."""

import numpy as np
import pandas as pd
import pytest

from app.core.heat import backtest, heat_points, predict_positives

MONTHS = pd.date_range("2023-01-01", "2025-11-01", freq="MS")


def _cm(seasonal: bool = True) -> pd.DataFrame:
    """Two communities sharing a wet season (positives double in Feb-Mar). A runs at 10 a
    month, B at 5. With seasonal=False both are flat."""
    rows = []
    for comm, lat, lon in [("A", -12.0, 130.0), ("B", -20.0, 120.0)]:
        for m in MONTHS:
            base = 10.0 if comm == "A" else 5.0
            if seasonal and m.month in (2, 3):
                base *= 2
            rows.append(
                {
                    "community_id": comm,
                    "community": f"Community {comm}",
                    "month": m,
                    "positives": int(base),
                    "tests": int(base * 2),
                    "lat": lat,
                    "lon": lon,
                }
            )
    return pd.DataFrame(rows)


def test_prediction_uses_shared_season_and_own_level():
    pred = predict_positives(_cm(), horizon=4).set_index(["community_id", "month"])
    assert pred.loc[("A", pd.Timestamp("2026-02-01")), "expected"] == pytest.approx(20, abs=1)
    assert pred.loc[("A", pd.Timestamp("2025-12-01")), "expected"] == pytest.approx(10, abs=1)
    assert pred.loc[("B", pd.Timestamp("2026-02-01")), "expected"] == pytest.approx(10, abs=1)
    assert pred.loc[("B", pd.Timestamp("2025-12-01")), "expected"] == pytest.approx(5, abs=1)
    assert pred.index.get_level_values("month").min() == pd.Timestamp("2025-12-01")


def test_heat_points_actual_month_against_own_usual():
    cm = _cm()
    pts = heat_points(cm, month=pd.Timestamp("2025-03-01")).set_index("community_id")
    assert pts.loc["A", "value"] == 20
    assert pts.loc["A", "usual"] == pytest.approx(
        cm[cm.community_id == "A"].positives.iloc[-13:-1].mean(), abs=2
    )
    assert pts.loc["A", "above_usual"] > 5
    assert pts.loc["B", "above_usual"] > 2  # B also doubles in March
    assert {"lat", "lon", "community"} <= set(pts.columns)


def test_heat_points_for_a_predicted_month():
    cm = _cm()
    pred = predict_positives(cm, horizon=4)
    pts = heat_points(cm, month=pd.Timestamp("2026-02-01"), prediction=pred).set_index(
        "community_id"
    )
    assert pts.loc["A", "value"] == pytest.approx(20, abs=1)
    assert bool(pts.loc["A", "predicted"])


def test_backtest_reports_error_against_a_simple_guess():
    res = backtest(_cm(), cutoff=pd.Timestamp("2025-01-01"), horizon=3)
    assert set(res) >= {"model_error", "naive_error", "months", "cutoff"}
    assert res["model_error"] < res["naive_error"]  # it learns the wet-season rise


def test_backtest_on_noise_is_not_magic():
    rng = np.random.default_rng(0)
    cm = _cm(seasonal=False)
    cm["positives"] = rng.poisson(10, len(cm))  # no pattern at all
    res = backtest(cm, cutoff=pd.Timestamp("2025-06-01"), horizon=3)
    assert res["model_error"] > 1  # can't predict pure noise
