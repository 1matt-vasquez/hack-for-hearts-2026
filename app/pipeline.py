"""The numbers behind the map, the panel and the demo chat, worked out once and cached.

Shared by the Heat map and Ask pages so they always agree.
"""

import pandas as pd
import streamlit as st

from app.core.features import SELECTED, build_features, compare_models, predict_with_features
from app.core.heat import backtest, predict_positives, season_index
from app.core.place_insights import community_insights, place_signals, region_insights
from app.core.silver import community_months, quiet_flags, trust_flags

# How far the map predicts past the last complete month. The first NEAR months use the tested
# prediction (the feature model, or the seasonal method if it does better); later months use
# the seasonal method only, a rough guide. On the organisers' data (last complete month
# November 2025) that is December 2025 to February 2027.
NEAR_MONTHS = 3
PREDICT_MONTHS = 15


@st.cache_data(show_spinner="Building the map...")
def prepare(tests: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict, list[dict]]:
    cm = community_months(tests)
    where = tests.groupby("community_id")[["lat", "lon"]].first().reset_index()
    cm = cm.merge(where, on="community_id", how="left")
    end = tests["visit_date"].max().normalize()
    cm = cm[cm["month"] + pd.offsets.MonthEnd(0) <= end]  # complete months only
    pred = predict_positives(cm, horizon=PREDICT_MONTHS)
    last = cm["month"].max()
    checks = [backtest(cm, last - pd.DateOffset(months=k), horizon=3) for k in (14, 11, 8, 5, 2)]
    return cm, pred, season_index(cm), checks


@st.cache_data(show_spinner="Training the prediction on every feature...")
def feature_model(_tables: dict, n_tests: int) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    del n_tests  # cache key only: the tables are too big to hash on every run
    f = build_features(_tables, _tables["trial_tests"])
    end = _tables["trial_tests"]["visit_date"].max().normalize()
    f = f[f["month"] + pd.offsets.MonthEnd(0) <= end]
    last = f["month"].max()
    cutoffs = [last - pd.DateOffset(months=k) for k in (14, 11, 8, 5, 2)]
    return f, predict_with_features(f, horizon=3), compare_models(f, cutoffs, keep=SELECTED)


@st.cache_data(show_spinner=False)
def insights(_tables: dict, _cm: pd.DataFrame, _pred: pd.DataFrame, key: str) -> tuple:
    """Per-community and per-region stories and 'where to look' reasons for the panel."""
    del key  # cache key only
    t = _tables["trial_tests"]
    quiet = quiet_flags(community_months(t))
    trust = trust_flags(t, _tables.get("gas_poct_runs"))
    signals = place_signals(t, _cm, _pred, quiet, trust)
    places = community_insights(t, quiet)
    for cid, info in places.items():
        info["signals"] = signals.get(cid, [])
    regions = region_insights(t)
    by_region = t.groupby("region")["community_id"].unique()
    names = t.groupby("community_id")["community"].first()
    for region, info in regions.items():
        flagged = sorted(names[c] for c in by_region.get(region, []) if signals.get(str(c)))
        info["signals"] = (
            [
                f"{len(flagged)} {'community' if len(flagged) == 1 else 'communities'} to check: "
                + ", ".join(flagged)
            ]
            if flagged
            else []
        )
    return places, regions, signals


def map_state(tables: dict[str, pd.DataFrame]) -> dict:
    """Everything the map, panel and chat need, from the organisers' tables."""
    tests = tables["trial_tests"]
    cm, simple_pred, season, checks = prepare(tests)
    feats, feature_pred, scores = feature_model(tables, len(tests))
    use_features = scores["model"] < min(scores["seasonal"], scores["average"])
    near_end = cm["month"].max() + pd.DateOffset(months=NEAR_MONTHS)
    near = feature_pred if use_features else simple_pred[simple_pred["month"] <= near_end]
    far = simple_pred[simple_pred["month"] > near_end]
    pred = pd.concat([near, far], ignore_index=True)
    places, regions, signals = insights(
        tables, cm, pred, f"{len(tests)}-{use_features}-{len(pred)}"
    )
    return {
        "cm": cm,
        "season": season,
        "checks": checks,
        "feats": feats,
        "scores": scores,
        "use_features": use_features,
        "pred": pred,
        "places": places,
        "regions": regions,
        "signals": signals,
    }
