"""Gold: where the records are, where Strep A is rising above its own usual, and where it may
rise next. Drawn on a bundled outline of Australia, so it works with no internet."""

import math
import os
from typing import Any, cast

import pandas as pd
import requests
import streamlit as st

from app.ausmap import ausmap
from app.ausmap.heat_map_adapter import heat_map_html
from app.core.features import (
    GROUPS,
    SELECTED,
    SELECTED_GROUPS,
    build_features,
    compare_models,
    group_check,
    predict_with_features,
)
from app.core.heat import (
    backtest,
    heat_points,
    map_counts,
    predict_positives,
    season_index,
)
from app.core.silver import community_months

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "trial_tests" not in tables:
    st.info(
        "This page needs the organisers' trial data: see the sidebar.",
        icon=":material/folder_open:",
    )
    st.stop()


def _google_key() -> str | None:
    """The Google Maps JavaScript API key from .streamlit/secrets.toml or the environment."""
    try:
        key = st.secrets.get("GOOGLE_MAPS_API_KEY")
    except FileNotFoundError:
        key = None
    return key or os.environ.get("GOOGLE_MAPS_API_KEY") or None


@st.cache_data(show_spinner=False, ttl=43200)
def _google_tiles(key: str) -> dict | None:
    """A Google Map Tiles session (lasts up to a day; we refresh twice a day), or None."""
    try:
        return ausmap.google_tiles(key)
    except (requests.RequestException, KeyError, ValueError):
        return None


@st.cache_data(show_spinner="Building the map...")
def _prepare(tests: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict, list[dict]]:
    cm = community_months(tests)
    where = tests.groupby("community_id")[["lat", "lon"]].first().reset_index()
    cm = cm.merge(where, on="community_id", how="left")
    end = tests["visit_date"].max().normalize()
    cm = cm[cm["month"] + pd.offsets.MonthEnd(0) <= end]  # complete months only
    pred = predict_positives(cm, horizon=3)
    last = cm["month"].max()
    checks = [backtest(cm, last - pd.DateOffset(months=k), horizon=3) for k in (14, 11, 8, 5, 2)]
    return cm, pred, season_index(cm), checks


tests = tables["trial_tests"]
cm, simple_pred, season, checks = _prepare(tests)


@st.cache_data(show_spinner="Training the prediction on every feature...")
def _feature_model(_tables: dict, n_tests: int) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    del n_tests  # cache key only: the tables are too big to hash on every run
    f = build_features(_tables, _tables["trial_tests"])
    end = _tables["trial_tests"]["visit_date"].max().normalize()
    f = f[f["month"] + pd.offsets.MonthEnd(0) <= end]
    last = f["month"].max()
    cutoffs = [last - pd.DateOffset(months=k) for k in (14, 11, 8, 5, 2)]
    return f, predict_with_features(f, horizon=3), compare_models(f, cutoffs, keep=SELECTED)


@st.cache_data(show_spinner="Checking each feature group (about half a minute)...")
def _group_check(_f: pd.DataFrame, n_rows: int) -> pd.DataFrame:
    del n_rows
    last = _f["month"].max()
    return group_check(_f, [last - pd.DateOffset(months=k) for k in (11, 5, 2)])


feats, feature_pred, scores = _feature_model(tables, len(tests))
use_features = scores["model"] < min(scores["seasonal"], scores["average"])
pred = feature_pred if use_features else simple_pred

SHOW = {
    "positives": "Positive Strep A tests",
    "tests": "All Strep A tests",
    "arf": "Rheumatic fever episodes",
    "rising": "Rising above its own usual",
    "predicted": "Predicted, next 3 months",
}
month_labels: dict[Any, str] = {}
month: Any = None

with st.sidebar:
    st.subheader("Map", anchor=False)
    show = st.radio("Show", list(SHOW), format_func=lambda k: SHOW[k], key="map_show")

    if show in ("positives", "tests", "arf"):
        if show == "arf":
            onset = pd.to_datetime(tables["arf_episodes"]["onset_date"], errors="coerce")
            years = sorted(onset.dt.year.dropna().astype(int).unique())
        else:
            years = sorted(tests["visit_date"].dt.year.dropna().astype(int).unique())
        year = st.select_slider(
            "Year", ["All years", *years], value="All years", key=f"map_year_{show}"
        )
        pts = map_counts(tables, tests, show, None if year == "All years" else int(year))
        pts["weight"] = pts["count"]
        pts["label"] = pts["count"].map(lambda v: f"{v:,}")
        legend_title = "Density of records"
        total_label, total = SHOW[show], f"{int(pts['count'].sum()):,}"
    else:
        if show == "rising":
            options = [pd.Timestamp(m) for m in sorted(cm["month"].unique())[-24:]]
        else:
            options = [pd.Timestamp(m) for m in sorted(pred["month"].unique())]
        month_labels = {m: m.strftime("%b %Y") for m in options}
        month = cast(
            pd.Timestamp,
            pd.Timestamp(
                st.select_slider(
                    "Month",
                    options=options,
                    value=options[-1] if show == "rising" else options[0],
                    format_func=lambda m: month_labels[m],
                    key=f"map_month_{show}",
                )
            ),
        )
        hp = heat_points(cm, month, prediction=pred)
        hp["clearly_above"] = hp["value"] > hp["usual"] + 2 * hp["usual"].clip(lower=1).map(
            math.sqrt
        )
        hp["count"] = hp["value"].round(1)
        pairs = zip(hp["value"], hp["usual"], strict=True)
        if show == "rising":
            pts = hp.assign(weight=hp["above_usual"])
            pts["label"] = [f"{v:.0f} positives (its usual: {u:.1f})" for v, u in pairs]
            legend_title = "Positives above its own usual"
            total_label = "Communities clearly above their own usual"
            total = f"{int(hp['clearly_above'].sum())}"
        else:
            pts = hp.assign(weight=hp["value"])
            pts["label"] = [f"about {v:.1f} expected (its usual: {u:.1f})" for v, u in pairs]
            legend_title = "Predicted positives"
            total_label = f"Predicted positives, {month_labels[month]}"
            total = f"{hp['value'].sum():,.0f}"

    google_key = _google_key()
    backgrounds = (["Google Maps"] if google_key else []) + ["Street map"]
    background = st.segmented_control(
        "Background",
        backgrounds,
        default=backgrounds[0],
        required=True,
        key="map_background",
        help="Both need internet. With no connection the map shows the outline of Australia.",
    )
    if not google_key:
        st.caption(
            "Google Maps: add `GOOGLE_MAPS_API_KEY` (with the Map Tiles API on) to "
            "`.streamlit/secrets.toml`."
        )
    st.metric(total_label, total)
    st.markdown(f"**{legend_title}**")
    st.html(
        "<div style='height:12px;border-radius:6px;background:linear-gradient(90deg,"
        + ",".join(ausmap.RAMP)
        + ")'></div><div style='display:flex;justify-content:space-between;"
        "font-size:0.8rem;opacity:0.75'><span>Fewer</span><span>More</span></div>"
    )
    st.caption(
        "Pins show the number. Click a region to zoom in; click a community for its card. "
        "Counts under 5 show as <5."
    )
    names = pts.set_index("community_id")["community"].sort_values()
    focus = st.selectbox(
        "Find a community",
        list(names.index),
        index=None,
        format_func=lambda c: names.get(c, c),
        placeholder="All of Australia",
        key=f"map_focus_{show}",
    )

predicted = show in ("rising", "predicted")
tiles = _google_tiles(google_key) if background == "Google Maps" and google_key else None
if background == "Google Maps" and google_key and tiles is None:
    st.warning(
        "Google refused the key (it needs the Map Tiles API), so the street map is shown.",
        icon=":material/key_off:",
    )
st.iframe(
    heat_map_html(
        pts,
        tables,
        "value" if predicted else "count",
        legend_title,
        hide_small=not predicted,
        decimals=1 if predicted else 0,
        focus=focus,
        tiles=tiles,
    ),
    height=560,
    alt=f"Zoomable map of Australia: {legend_title.lower()}, with a pin for each region and, "
    "closer in, each invented trial community",
)

st.info(
    "**This map shows synthetic data.** The communities are invented. More colour means more "
    "records, which depends on how many people live there and how many are tested. Do not use "
    "it to compare or rank real places. A person checks anything here before acting.",
    icon=":material/map:",
)

if show == "rising":
    flagged = pts[pts["clearly_above"]].sort_values("community")
    st.subheader(f"Clearly above their own usual: {month_labels[month]}", anchor=False)
    if flagged.empty:
        st.success("No community is clearly above its own usual this month.")
    else:
        st.dataframe(
            flagged[["community", "count", "usual"]]
            .assign(usual=flagged["usual"].round(1))
            .rename(
                columns={
                    "community": "Community",
                    "count": "Positives",
                    "usual": "Its usual month",
                }
            ),
            hide_index=True,
            alt=f"Communities clearly above their own usual in {month_labels[month]}, by name",
        )
    st.caption(
        "**Rule:** flagged when positives exceed the community's own usual (its last 12 "
        "months) by more than chance would explain (usual + 2 × √usual). Listed by name, never "
        "ranked. Worth checking with the clinic: school or household clusters, visiting family, "
        "skin-pack stock."
    )

with st.expander(
    "How the prediction works, which features it uses, and how good it is",
    expanded=show == "predicted",
):
    chosen = "the feature model" if use_features else "the seasonal method"
    st.markdown(
        f"**The map's predicted months use {chosen}**, whichever missed least when we hid "
        "recent months and predicted them 1 to 3 months ahead (five times). Everything is "
        "per community per month; nothing is about a person."
    )
    with st.container(horizontal=True):
        st.metric("Feature model: typical miss", f"{scores['model']:.2f} positives", border=True)
        st.metric("Seasonal method", f"{scores['seasonal']:.2f} positives", border=True)
        st.metric("Last year's average", f"{scores['average']:.2f} positives", border=True)
    st.caption(
        f"Over {scores['n']} predictions. Most communities have only 3 or 4 positives a "
        "month, so even the best method misses by more than one. A nudge to look, not a "
        "forecast."
    )
    st.markdown(
        "**Feature model:** a gradient-boosted Poisson model (suited to small counts), one per "
        "horizon, that only sees what was known before the month it predicts. We tested 13 "
        "feature groups and kept the 7 that made predictions better (forward selection):"
    )
    st.markdown(
        "\n".join(
            f"- {'**kept**' if name in SELECTED_GROUPS else 'tested, not kept'}: {name}"
            for name in GROUPS
        )
    )
    st.caption(
        "Across 13 sets of hidden months (1,677 predictions): kept groups 1.49 positives off, "
        "all groups 1.52, seasonal method 1.52, last year's average 1.61. About 2% better than "
        "the seasonal method: real, but small."
    )
    st.markdown(
        "**Left out, and why:** rainfall (the communities are invented, so real weather "
        "can't be attached honestly; the wet-season and calendar features stand in); housing "
        "crowding (real data about real places, against the ground rules); ceremony seasons "
        "(needs the communities' own input); healthy-skin packs and staffing (not in the "
        "data). School holidays are an approximate national pattern, not each state's terms."
    )
    if st.button("Check which feature groups help", icon=":material/science:", key="group_check"):
        st.session_state["group_check_done"] = True
    if st.session_state.get("group_check_done"):
        check = _group_check(feats, len(feats))
        st.dataframe(
            check.assign(help=check["help"].round(3)).rename(
                columns={
                    "group": "Feature group",
                    "features": "Features",
                    "help": "Miss gets worse without it by",
                }
            ),
            hide_index=True,
            alt="How much the prediction's typical miss grows when each feature group is "
            "removed; positive means the group helps",
        )
        st.caption(
            "Positive = the prediction gets worse without this group, so it helps. Zero or "
            "negative = it adds nothing on this synthetic data. Groups that don't help could "
            "be dropped."
        )
    st.markdown("**The wet-season pattern** (used by the seasonal method):")
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    season_df = pd.DataFrame({"month": months, "index": [season[i] for i in range(1, 13)]})
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis", "valueFormatter": "%.2f"},
            "grid": {"containLabel": True, "left": 8, "right": 16},
            "dataset": {"source": season_df},
            "xAxis": {"type": "category"},
            "yAxis": {"type": "value", "min": 0},
            "series": [
                {
                    "type": "bar",
                    "encode": {"x": "month", "y": "index"},
                    "itemStyle": {"color": "#BD8650"},
                    "markLine": {
                        "symbol": "none",
                        "data": [{"yAxis": 1}],
                        "label": {"show": False},
                    },
                }
            ],
        },
        alt="How busy each calendar month is compared with an average month: highest January "
        "to March, lowest August and September",
    )
    st.caption("1.0 = an average month across all trial communities. The wet season runs above it.")
