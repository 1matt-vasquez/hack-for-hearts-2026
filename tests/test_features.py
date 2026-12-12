"""The feature model: every feature present, no peeking at the future, honest comparison."""

import pandas as pd
import pytest

from app.core.features import (
    BASE,
    FEATURES,
    GROUPS,
    build_features,
    compare_models,
    design,
    nearby_sums,
    predict_with_features,
)
from app.core.heat import season_index


@pytest.fixture(scope="module")
def feats(trial_tables, trial_joined):
    f = build_features(trial_tables, trial_joined)
    end = trial_joined["visit_date"].max().normalize()
    return f[f["month"] + pd.offsets.MonthEnd(0) <= end]


def test_every_feature_is_built(feats):
    for col in BASE:
        assert col in feats.columns, col
    assert len(FEATURES) == sum(len(c) for c in GROUPS.values())
    assert feats.groupby(["community_id", "month"]).size().max() == 1


def test_design_only_uses_the_past(feats):
    index = season_index(feats[["month", "positives"]])
    rows = design(feats, 2, index).set_index(["community_id", "month"])
    f = feats.set_index(["community_id", "month"])
    cid = feats["community_id"].iloc[0]
    month = pd.Timestamp("2025-06-01")
    assert rows.loc[(cid, month), "tests"] == f.loc[(cid, month - pd.DateOffset(months=2)), "tests"]
    assert rows.loc[(cid, month), "target"] == f.loc[(cid, month), "positives"]


def test_nearby_sums_skip_self_and_far_places():
    frame = pd.DataFrame(
        {
            "community_id": ["A", "B", "C"],
            "month": pd.Timestamp("2025-01-01"),
            "lat": [-12.0, -12.5, -30.0],  # A and B ~55 km apart, C far away
            "lon": [130.0, 130.0, 120.0],
            "positives": [5, 3, 100],
        }
    )
    assert nearby_sums(frame, "positives").tolist() == [3, 5, 0]


def test_compare_models_reports_all_three(feats):
    last = feats["month"].max()
    res = compare_models(feats, [last - pd.DateOffset(months=2)], iters=60)
    assert set(res) == {"model", "seasonal", "average", "n"}
    assert res["n"] > 0


def test_predict_with_features_gives_three_future_months(feats):
    pred = predict_with_features(feats, horizon=3)
    assert pred["month"].nunique() == 3
    assert pred["month"].min() > feats["month"].max()
    assert (pred["expected"] >= 0).all()
    assert len(pred) == 3 * feats["community_id"].nunique()
