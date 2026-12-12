"""Gold: where the records are, where Strep A is rising above its own usual, and where it may
rise next. Drawn on a bundled outline of Australia, so it works with no internet."""

import base64
import io
import json
import math
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st
from PIL import Image

from app.core.heat import (
    backtest,
    density_image,
    heat_points,
    land_mask,
    map_counts,
    predict_positives,
    season_index,
)
from app.core.offline import is_online
from app.core.silver import community_months

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "trial_tests" not in tables:
    st.info(
        "This page needs the organisers' trial data: see the sidebar.",
        icon=":material/folder_open:",
    )
    st.stop()

OUTLINE = Path(__file__).resolve().parents[1] / "app" / "assets" / "australia_states.geojson"
EARTH: list[tuple[int, int, int]] = [
    (254, 232, 170),
    (250, 196, 110),
    (236, 140, 60),
    (206, 84, 32),
    (150, 40, 20),
    (95, 20, 10),
]
CELL = 0.1  # degrees per heat pixel


BOUNDS = (110.0, -45.0, 156.0, -9.0)  # west, south, east, north


@st.cache_data(show_spinner=False)
def _outline() -> dict:
    return json.loads(OUTLINE.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def _land() -> np.ndarray:
    """Which heat pixels are on land (worked out once)."""
    west, south, east, north = BOUNDS
    lons = west + CELL * (np.arange(round((east - west) / CELL)) + 0.5)
    lats = north - CELL * (np.arange(round((north - south) / CELL)) + 0.5)
    return land_mask(*np.meshgrid(lons, lats), _outline())


@st.cache_data(show_spinner=False, max_entries=64)
def _heat_png(points: pd.DataFrame) -> str:
    """Smoothed density with a fading warm colour ramp, clipped to land, as a PNG data URL."""
    img = density_image(
        points,
        BOUNDS,
        _outline(),
        cell=CELL,
        sigma=1.3,
        bands=EARTH,
        smooth=True,
        mask=_land(),
    )
    buf = io.BytesIO()
    Image.fromarray(img, mode="RGBA").save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


@st.cache_data(show_spinner=False, ttl=60)
def _online() -> bool:
    return is_online()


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
cm, pred, season, checks = _prepare(tests)

SHOW = {
    "positives": "Positive Strep A tests",
    "tests": "All Strep A tests",
    "arf": "Rheumatic fever episodes",
    "rising": "Rising above its own usual",
    "predicted": "Predicted, next 3 months",
}
left, right = st.columns([1, 2.4], gap="large")
month_labels: dict[Any, str] = {}
month: Any = None

with left:
    st.subheader("Where the records are", anchor=False)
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

    st.markdown(f"**{legend_title}**")
    st.html(
        "<div style='height:14px;border-radius:7px;background:linear-gradient(90deg,"
        + ",".join(f"rgb({r},{g},{b})" for r, g, b in EARTH)
        + ")'></div><div style='display:flex;justify-content:space-between;font-size:0.8rem;"
        "opacity:0.75'><span>Fewer</span><span>More</span></div>"
    )
    st.caption("Each dot is an invented community. Point at a dot to see its count.")
    street = (
        st.segmented_control(
            "Background",
            ["Street map", "Outline (offline)"],
            default="Street map" if _online() else "Outline (offline)",
            required=True,
            key="map_background",
            help="The street map needs internet. The outline is built in and always works.",
        )
        == "Street map"
    )
    st.metric(total_label, total)

with right:
    ocean = [{"polygon": [[105, -47], [160, -47], [160, -7], [105, -7]]}]
    backdrop = [
        pdk.Layer(
            "PolygonLayer",
            ocean,
            get_polygon="polygon",
            get_fill_color=[214, 226, 230],
            stroked=False,
        ),
        pdk.Layer(
            "GeoJsonLayer",
            _outline(),
            get_fill_color=[250, 247, 242],
            get_line_color=[160, 120, 90],
            line_width_min_pixels=1,
            stroked=True,
            filled=True,
        ),
    ]
    layers = [
        *([] if street else backdrop),
        pdk.Layer(
            "BitmapLayer",
            image="'"
            + _heat_png(pts[["lon", "lat", "weight"]])
            + "'",  # quoted: text, not a formula
            bounds=list(BOUNDS),
            opacity=1.0,
        ),
        pdk.Layer(
            "ScatterplotLayer",
            pts,
            get_position=["lon", "lat"],
            get_radius=14000,
            radius_min_pixels=3,
            get_fill_color=[35, 40, 45, 220],
            get_line_color=[255, 255, 255],
            line_width_min_pixels=1,
            stroked=True,
            pickable=True,
        ),
    ]
    st.pydeck_chart(
        pdk.Deck(
            layers=layers,
            initial_view_state=pdk.ViewState(latitude=-26.0, longitude=134.0, zoom=3.35),
            map_provider="carto" if street else None,
            map_style="light" if street else None,
            tooltip={"text": "{community}\n{label}"},
        ),
        height=600,
        alt=f"Map of Australia with state borders showing {legend_title.lower()} around the "
        "invented trial communities, as a heat layer with a dot for each community",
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

with st.expander("How the prediction works, and how good it is", expanded=show == "predicted"):
    ok = [c for c in checks if c["n"]]
    model = sum(c["model_error"] for c in ok) / len(ok)
    naive = sum(c["naive_error"] for c in ok) / len(ok)
    better = sum(c["model_error"] < c["naive_error"] for c in ok)
    st.markdown(
        "Each community's own level over its last 12 months, times how busy that calendar "
        "month usually is across all communities (the wet-season pattern below). Inputs: "
        "monthly positive counts and the calendar month. Nothing about people."
    )
    with st.container(horizontal=True):
        st.metric("Typical miss: our prediction", f"{model:.1f} positives", border=True)
        st.metric("Typical miss: last year's average", f"{naive:.1f} positives", border=True)
        st.metric("Tests where ours was closer", f"{better} of {len(ok)}", border=True)
    st.caption(
        "We hid recent months, predicted them three months ahead and compared with what "
        "happened, five times. Misses are per community per month. A nudge to look, not a "
        "forecast."
    )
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
