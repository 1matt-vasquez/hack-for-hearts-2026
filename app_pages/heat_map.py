"""Gold: where is Strep A rising above its own usual, now and in the next three months?
A map for regional RHD teams. Heat shows positives ABOVE each place's own usual, never raw
counts, so it doesn't rank places; a person reviews anything flagged before acting."""

import math
from typing import cast

import pandas as pd
import pydeck as pdk
import streamlit as st

from app.core.heat import backtest, heat_points, predict_positives, season_index
from app.core.silver import community_months

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "trial_tests" not in tables:
    st.info(
        "This page needs the organisers' trial data: see the sidebar.",
        icon=":material/folder_open:",
    )
    st.stop()


@st.cache_data(show_spinner="Building the heat map...")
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


cm, pred, season, checks = _prepare(tables["trial_tests"])

st.caption(
    "For regional RHD teams: where are Strep A positives running above that place's own "
    "usual, and where might they next? Heat shows only the extra positives above each "
    "community's usual (its average over the previous 12 months), so a big community isn't "
    "hot just for being big. A person reviews anything flagged before acting."
)

past = sorted(cm["month"].unique())[-24:]
future = sorted(pred["month"].unique())
options = [pd.Timestamp(m) for m in past + future]
labels = {m: m.strftime("%b %Y") + (" (predicted)" if m in set(future) else "") for m in options}
with st.container(border=True, horizontal=True, vertical_alignment="bottom"):
    month = st.select_slider(
        "Month",
        options=options,
        value=pd.Timestamp(past[-1]),
        format_func=lambda m: labels[m],
        key="heat_month",
    )
    basemap = st.toggle(
        "Base map",
        value=True,
        key="heat_basemap",
        help="The background map needs internet. Turn it off when offline: the heat still shows.",
    )

month = cast(pd.Timestamp, pd.Timestamp(month))
pts = heat_points(cm, month, prediction=pred)
is_pred = bool(pts["predicted"].any()) if len(pts) else False
pts = pts.assign(
    clearly_above=pts["value"] > pts["usual"] + 2 * pts["usual"].clip(lower=1).map(math.sqrt),
    shown=pts["value"].round(1),
    usual_shown=pts["usual"].round(1),
)

if is_pred:
    st.warning(
        f"**{labels[month]}** is a prediction, not data: each community's own level over its "
        "last 12 months, times the usual wet-season pattern.",
        icon=":material/online_prediction:",
    )

view = pdk.ViewState(
    latitude=float(pts["lat"].mean()) if len(pts) else -20.0,
    longitude=float(pts["lon"].mean()) if len(pts) else 133.0,
    zoom=3.4,
)
layers = [
    pdk.Layer(
        "HeatmapLayer",
        data=pts[pts["above_usual"] > 0],
        get_position=["lon", "lat"],
        get_weight="above_usual",
        radius_pixels=60,
        intensity=1.2,
        threshold=0.05,
        color_range=[
            [255, 237, 160],
            [254, 217, 118],
            [254, 178, 76],
            [253, 141, 60],
            [240, 59, 32],
            [189, 0, 38],
        ],
    ),
    pdk.Layer(
        "ScatterplotLayer",
        data=pts,
        get_position=["lon", "lat"],
        get_radius=9000,
        get_fill_color=[15, 110, 110, 160],
        pickable=True,
    ),
]
st.pydeck_chart(
    pdk.Deck(
        layers=layers,
        initial_view_state=view,
        map_style="light" if basemap else None,
        map_provider="carto" if basemap else None,
        tooltip={"text": "{community}\nPositives: {shown}\nIts usual month: {usual_shown}"},
    ),
    height=520,
    alt=f"Map of the trial communities for {labels[month]}: heat marks places where Strep A "
    f"positives are above that place's own usual; {int(pts['clearly_above'].sum())} are "
    "clearly above",
)
st.caption(
    "Teal dots: every trial community. Warm colours: extra positives above that community's "
    "own usual. Hover over a dot for its numbers."
)

st.subheader(f"Clearly above their own usual: {labels[month]}", anchor=False)
flagged = pts[pts["clearly_above"]].sort_values("community")
if flagged.empty:
    st.success("No community is clearly above its own usual this month.")
else:
    st.dataframe(
        flagged[["community", "shown", "usual_shown"]].rename(
            columns={
                "community": "Community",
                "shown": "Predicted positives" if is_pred else "Positives",
                "usual_shown": "Its usual month",
            }
        ),
        hide_index=True,
        alt=f"Communities clearly above their own usual in {labels[month]}, in name order",
    )
st.caption(
    "**Rule:** flagged when positives exceed the community's usual by more than chance would "
    "explain (usual + 2 × √usual). Listed by name, never ranked. Worth checking with the "
    "clinic: school or household clusters, visiting family, skin-pack stock, staffing."
)

st.subheader("How good is the prediction?", anchor=False)
ok = [c for c in checks if c["n"]]
model = sum(c["model_error"] for c in ok) / len(ok)
naive = sum(c["naive_error"] for c in ok) / len(ok)
better = sum(c["model_error"] < c["naive_error"] for c in ok)
with st.container(horizontal=True):
    st.metric("Typical miss: our prediction", f"{model:.1f} positives", border=True)
    st.metric("Typical miss: last year's average", f"{naive:.1f} positives", border=True)
    st.metric("Tests where ours was closer", f"{better} of {len(ok)}", border=True)
st.caption(
    "We hid recent months, predicted them three months ahead, and compared with what "
    "happened, five times. Misses are per community per month; most communities have only "
    "3 or 4 positives a month, so a single month is always noisy. Treat predictions as a "
    "nudge to look, not a forecast to plan on."
)

st.subheader("The wet-season pattern", anchor=False)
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
                "markLine": {"symbol": "none", "data": [{"yAxis": 1}], "label": {"show": False}},
            }
        ],
    },
    alt="How busy each calendar month is compared with an average month: highest January to "
    "March, lowest August and September",
)
st.caption(
    "1.0 = an average month across all trial communities. The wet season (about November to "
    "April) runs above it. This pattern is what the prediction uses. Synthetic data: an "
    "illustration of the method, not a finding about any place."
)
