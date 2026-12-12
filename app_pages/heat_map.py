"""Gold: where the records are, where Strep A is rising above its own usual, and where it may
rise next. Drawn on a bundled outline of Australia, so it works with no internet."""

import json
import math
from typing import Any, cast

import pandas as pd
import streamlit as st

from app.ausmap import ausmap
from app.ausmap.heat_map_adapter import heat_map_html
from app.core.features import (
    GROUPS,
    SELECTED_GROUPS,
    group_check,
)
from app.core.heat import (
    heat_points,
    map_counts,
    onto_land,
)
from app.pipeline import NEAR_MONTHS, PREDICT_MONTHS, map_state

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "trial_tests" not in tables:
    st.info(
        "This page needs the organisers' trial data: see the sidebar.",
        icon=":material/folder_open:",
    )
    st.stop()


tests = tables["trial_tests"]


@st.cache_data(show_spinner="Checking each feature group (about half a minute)...")
def _group_check(_f: pd.DataFrame, n_rows: int) -> pd.DataFrame:
    del n_rows
    last = _f["month"].max()
    return group_check(_f, [last - pd.DateOffset(months=k) for k in (11, 5, 2)])


@st.cache_data(show_spinner=False)
def _on_land(communities: pd.DataFrame) -> pd.DataFrame:
    """Display positions: invented communities whose rough location falls in the sea are
    nudged just onto land. The data itself is unchanged."""
    states = json.loads((ausmap.ASSETS / "australia_states.json").read_text())
    outline = {
        "features": [
            {"geometry": {"type": "MultiPolygon", "coordinates": s["polygons"]}} for s in states
        ]
    }
    shown = onto_land(communities[["community_id", "lon", "lat"]], outline)
    return shown.set_index("community_id")[["lat", "lon", "moved"]]


state = map_state(tables)
cm, season, feats, scores = state["cm"], state["season"], state["feats"], state["scores"]
use_features, pred = state["use_features"], state["pred"]
place_info, region_info, signals = state["places"], state["regions"], state["signals"]

MIN_TESTS_FOR_RATE = 20
SHOW = {
    "rate": "Positive rate (% of tests)",
    "positives": "Positive Strep A tests",
    "tests": "All Strep A tests",
    "arf": "Rheumatic fever episodes",
    "rising": "Above its own usual",
}
ALL_TIME = "All time"
region_text: dict[str, str] = {}
actual_months = [pd.Timestamp(m) for m in sorted(cm["month"].unique())]
future_months = [pd.Timestamp(m) for m in sorted(pred["month"].unique())]
# The map opens on this month's prediction (or the nearest predicted month).
this_month = pd.Timestamp.today().to_period("M").to_timestamp()
near_end = actual_months[-1] + pd.DateOffset(months=NEAR_MONTHS)

with st.sidebar:
    st.subheader("Map", anchor=False)
    # Opens on positive tests, the only view with predicted months, so the slider reaches
    # three months ahead and starts on the first predicted month.
    show = st.radio(
        "Show",
        list(SHOW),
        index=list(SHOW).index("positives"),
        format_func=lambda k: SHOW[k],
        key="map_show",
    )
    layers = st.segmented_control(
        "On the map",
        ["Numbers", "Heat", "Both"],
        default="Both",
        required=True,
        key="map_layers",
        help="Numbers: a pin with the count for each region or community. Heat: a colour "
        "glow where there are more. Both together.",
    )

    # One time slider: every month we have, then the predicted months (positives only).
    if show == "arf":
        onset = pd.to_datetime(tables["arf_episodes"]["onset_date"], errors="coerce")
        months = [
            pd.Timestamp(m)
            for m in sorted(onset.dt.to_period("M").dt.to_timestamp().dropna().unique())
        ]
        future: list[pd.Timestamp] = []
    elif show == "rising":
        months, future = actual_months[12:], future_months
    else:
        months = actual_months
        future = future_months if show == "positives" else []  # predictions are positive counts
    options: list[Any] = ([ALL_TIME] if show != "rising" else []) + months + future
    label = {
        o: o if o == ALL_TIME else o.strftime("%b %Y") + (" (predicted)" if o in future else "")
        for o in options
    }
    when = st.select_slider(
        "When",
        options=options,
        value=months[-1]
        if show == "rising"
        else min(max(this_month, future[0]), future[-1])
        if future
        else options[0],
        format_func=lambda o: label[o],
        key=f"map_when_{show}",
        help=f"Slide through every month in the data. For positive tests the last "
        f"{PREDICT_MONTHS} steps are predictions: the first {NEAR_MONTHS} tested, the rest a "
        "rough guide from the seasonal pattern.",
    )
    is_pred = when in future
    month = None if when == ALL_TIME else cast(pd.Timestamp, pd.Timestamp(when))

    if show == "rising" or is_pred:
        hp = heat_points(cm, cast(pd.Timestamp, month), prediction=pred)
        hp["clearly_above"] = hp["value"] > hp["usual"] + 2 * hp["usual"].clip(lower=1).map(
            math.sqrt
        )
        hp["count"] = hp["value"].round(0).astype(int)
        pairs = list(zip(hp["value"], hp["usual"], strict=True))
        if show == "rising":
            pts = hp.assign(weight=hp["above_usual"])
            word = "expected" if is_pred else "positives"
            pts["label"] = [f"{v:.0f} {word} (its usual: {u:.0f})" for v, u in pairs]
            legend_title = "Positives above its own usual"
            total_label = f"Clearly above their own usual, {label[when]}"
            total = f"{int(hp['clearly_above'].sum())}"
        else:
            pts = hp.assign(weight=hp["value"])
            pts["label"] = [f"about {v:.0f} expected (its usual: {u:.0f})" for v, u in pairs]
            legend_title = "Predicted positive tests"
            total_label = f"Predicted positives, {label[when]}"
            total = f"{hp['value'].sum():,.0f}"
    elif show == "rate":
        # Share of tests that were positive, so more testing doesn't look like more Strep A.
        allt = map_counts(tables, tests, "tests", month=month)
        pos = map_counts(tables, tests, "positives", month=month)[["community_id", "count"]]
        pts = allt.merge(pos.rename(columns={"count": "pos"}), on="community_id", how="left")
        pts["pos"] = pts["pos"].fillna(0)
        ok = pts["count"] >= MIN_TESTS_FOR_RATE
        rate = pts["pos"] / pts["count"]
        pts["label"] = [
            f"{int(p)} of {int(n)} tests positive"
            if good
            else f"fewer than {MIN_TESTS_FOR_RATE} tests"
            for p, n, good in zip(pts["pos"], pts["count"], ok, strict=True)
        ]
        pts["weight"] = rate.where(ok, 0.0)
        pts["count"] = (rate * 100).round(0).where(ok)
        in_month = tests
        if month is not None:
            in_month = tests[tests["visit_date"].dt.to_period("M").dt.to_timestamp() == month]
        by_region = in_month.groupby("region").agg(
            n=("result", "size"), pos=("result", lambda r: (r == "Positive").sum())
        )
        region_text = {
            str(r): f"{row.pos / row.n:.0%}" if row.n >= MIN_TESTS_FOR_RATE else "–"
            for r, row in by_region.iterrows()
        }
        legend_title = SHOW[show]
        total_label = f"Positive rate, {label[when]}"
        overall = (in_month["result"] == "Positive").sum() / max(1, len(in_month))
        total = f"{overall:.0%}"
    else:
        pts = map_counts(tables, tests, show, month=month)
        pts["weight"] = pts["count"]
        pts["label"] = pts["count"].map(lambda v: f"{v:,}")
        legend_title = SHOW[show]
        total_label = f"{SHOW[show]}, {label[when]}"
        total = f"{int(pts['count'].sum()):,}"

    if is_pred and month is not None and month > near_end:
        st.warning(
            f"A rough guide, not data: {label[when].split(' (')[0]} is more than {NEAR_MONTHS} "
            f"months past the data (it ends {actual_months[-1]:%B %Y}), so this is each place's "
            "own usual level and the seasonal pattern only.",
            icon=":material/online_prediction:",
        )
    elif is_pred:
        st.warning("A prediction, not data: a nudge to look.", icon=":material/online_prediction:")
    st.metric(total_label, total)
    st.markdown(f"**{legend_title}**")
    st.html(
        "<div style='height:12px;border-radius:6px;background:linear-gradient(90deg,"
        + ",".join(ausmap.RAMP)
        + ")'></div><div style='display:flex;justify-content:space-between;"
        "font-size:0.8rem;opacity:0.75'><span>Fewer</span><span>More</span></div>"
    )
    st.caption(
        "Click a region pin to zoom in and open its story; click a community for its own. "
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

spots = _on_land(tables["communities"])
pts = pts.assign(
    lat=pts["community_id"].map(spots["lat"]).fillna(pts["lat"]),
    lon=pts["community_id"].map(spots["lon"]).fillna(pts["lon"]),
)
st.iframe(
    heat_map_html(
        pts,
        tables,
        "count",
        legend_title,
        hide_small=not is_pred and show != "rate",
        suffix="%" if show == "rate" else "",
        region_text=region_text if show == "rate" else None,
        layers=layers,
        decimals=0,
        focus=focus,
        insights=place_info,
        region_insights=region_info,
    ),
    height=560,
    alt=f"Zoomable map of Australia: {legend_title.lower()}, with a pin for each region and, "
    "closer in, each invented trial community",
)

st.subheader("Places to check this month", anchor=False)
names = tests.groupby("community_id").agg(
    community=("community", "first"), region=("region", "first")
)
check = [
    {
        "Community": names.at[cid, "community"],
        "Region": names.at[cid, "region"],
        "Why": " · ".join(why),
    }
    for cid, why in signals.items()
    if why and cid in names.index
]
if check:
    st.dataframe(
        pd.DataFrame(check).sort_values(["Region", "Community"]),
        hide_index=True,
        height=min(320, 38 + 35 * len(check)),
        column_config={"Why": st.column_config.TextColumn(width="large")},
        alt="Communities with a reason to check in this month, by region and name, with reasons",
    )
st.caption(
    "Reasons, not scores: listed by region and name, never ranked. Each reason compares a "
    "community with its own history or the program standard. Click a pin for its full story."
)

st.info(
    "**This map shows synthetic data.** The communities are invented. More colour means more "
    "records, which depends on how many people live there and how many are tested. Do not use "
    "it to compare or rank real places. A person checks anything here before acting. "
    f"{int(spots['moved'].sum())} invented communities whose rough location falls in the sea "
    "are drawn just inland; the data is unchanged.",
    icon=":material/map:",
)

if show == "rising":
    flagged = pts[pts["clearly_above"]].sort_values("community")
    st.subheader(f"Clearly above their own usual: {label[when]}", anchor=False)
    if flagged.empty:
        st.success("No community is clearly above its own usual this month.")
    else:
        st.dataframe(
            flagged[["community", "count", "usual"]]
            .assign(usual=flagged["usual"].round(0).astype(int), count=flagged["count"].astype(int))
            .rename(
                columns={
                    "community": "Community",
                    "count": "Positives",
                    "usual": "Its usual month",
                }
            ),
            hide_index=True,
            alt=f"Communities clearly above their own usual in {label[when]}, by name",
        )
    st.caption(
        "**Rule:** flagged when positives exceed the community's own usual (its last 12 "
        "months) by more than chance would explain (usual + 2 × √usual). Listed by name, never "
        "ranked. Worth checking with the clinic: school or household clusters, visiting family, "
        "skin-pack stock."
    )

with st.expander(
    "How the prediction works, which features it uses, and how good it is",
    expanded=is_pred,
):
    chosen = "the feature model" if use_features else "the seasonal method"
    st.markdown(
        f"**The first {NEAR_MONTHS} predicted months use {chosen}**, whichever missed least "
        "when we hid recent months and predicted them 1 to 3 months ahead (five times). "
        f"Months {NEAR_MONTHS + 1} to {PREDICT_MONTHS} use the seasonal method only (each "
        "place's own usual level, times how busy that month usually is): a rough guide. "
        "Tested the same way 13 to 15 months ahead, it missed by 1.46 positives, about as much "
        "as 1 to 3 months ahead, because this synthetic data is very steady from year to year. "
        "Real data would not be. Everything is per community per month; nothing is about a "
        "person."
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
