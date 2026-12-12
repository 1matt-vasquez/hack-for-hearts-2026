"""Gold: where the records are, where Strep A is rising above its own usual, and where it may
rise next. Drawn on a bundled outline of Australia, so it works with no internet."""

import base64
import io
import json
import math
import os
from pathlib import Path
from typing import Any, cast

import numpy as np
import pandas as pd
import pydeck as pdk
import streamlit as st
from PIL import Image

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


def _google_key() -> str | None:
    """The Google Maps JavaScript API key from .streamlit/secrets.toml or the environment."""
    try:
        key = st.secrets.get("GOOGLE_MAPS_API_KEY")
    except FileNotFoundError:
        key = None
    return key or os.environ.get("GOOGLE_MAPS_API_KEY") or None


GOOGLE_STYLE = [
    {"featureType": "poi", "stylers": [{"visibility": "off"}]},
    {"featureType": "transit", "stylers": [{"visibility": "off"}]},
    {"featureType": "road", "elementType": "labels", "stylers": [{"visibility": "off"}]},
    {"featureType": "road", "elementType": "geometry", "stylers": [{"color": "#ffffff"}]},
    {"featureType": "road.local", "stylers": [{"visibility": "off"}]},
    {"featureType": "administrative.land_parcel", "stylers": [{"visibility": "off"}]},
    {"featureType": "landscape", "stylers": [{"color": "#f4f2ee"}]},
    {"featureType": "water", "stylers": [{"color": "#dde6ea"}]},
    {
        "featureType": "administrative.province",
        "elementType": "geometry.stroke",
        "stylers": [{"color": "#b8a48f"}, {"weight": 1}],
    },
]


def _google_map_html(key: str, heat_png: str, points: pd.DataFrame) -> str:
    """A simplified Google map with our heat image laid over Australia and a dot per community.
    Text from the data is passed as JSON and shown with textContent, never as HTML."""
    west, south, east, north = BOUNDS
    data = json.dumps(points.to_dict("records"))
    return f"""<!doctype html><html><head><meta charset="utf-8">
<style>html,body,#map{{height:100%;margin:0}} .tip{{font:13px system-ui,sans-serif}}</style>
</head><body><div id="map"></div><script>
const HEAT = {json.dumps(heat_png)};
const POINTS = {data};
const STYLE = {json.dumps(GOOGLE_STYLE)};
function init() {{
  const map = new google.maps.Map(document.getElementById("map"), {{
    center: {{lat: -26.0, lng: 134.0}}, zoom: 4, styles: STYLE,
    disableDefaultUI: true, zoomControl: true, gestureHandling: "cooperative"
  }});
  new google.maps.GroundOverlay(HEAT,
    {{north: {north}, south: {south}, east: {east}, west: {west}}},
    {{opacity: 0.95, clickable: false}}).setMap(map);
  const info = new google.maps.InfoWindow();
  for (const p of POINTS) {{
    const m = new google.maps.Marker({{
      position: {{lat: p.lat, lng: p.lon}}, map,
      icon: {{path: google.maps.SymbolPath.CIRCLE, scale: 4, fillColor: "#23282d",
              fillOpacity: 0.9, strokeColor: "#ffffff", strokeWeight: 1}}
    }});
    m.addListener("mouseover", () => {{
      const box = document.createElement("div"); box.className = "tip";
      const name = document.createElement("b"); name.textContent = p.community;
      const line = document.createElement("div"); line.textContent = p.label;
      box.append(name, line); info.setContent(box); info.open({{map, anchor: m}});
    }});
    m.addListener("mouseout", () => info.close());
  }}
}}
window.gm_authFailure = () => {{
  document.getElementById("map").textContent =
    "Google Maps refused the API key. Check the Maps JavaScript API is enabled and the key "
    + "allows this address.";
}};
</script>
<script async src="https://maps.googleapis.com/maps/api/js?key={key}&callback=init&v=weekly">
</script></body></html>"""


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
    backgrounds = (["Google Maps"] if google_key else []) + ["Street map", "Outline (offline)"]
    background = st.segmented_control(
        "Background",
        backgrounds,
        default=backgrounds[0] if _online() else "Outline (offline)",
        required=True,
        key="map_background",
        help="Google Maps and the street map need internet. The outline is built in and always "
        "works.",
    )
    street = background == "Street map"
    if not google_key:
        st.caption(
            "Google Maps: add `GOOGLE_MAPS_API_KEY` to `.streamlit/secrets.toml` to switch it on."
        )

with st.container(horizontal=True, vertical_alignment="center", gap="large"):
    st.metric(total_label, total, border=True, width="content")
    with st.container(width=320):
        st.markdown(f"**{legend_title}**")
        st.html(
            "<div style='height:14px;border-radius:7px;background:linear-gradient(90deg,"
            + ",".join(f"rgb({r},{g},{b})" for r, g, b in EARTH)
            + ")'></div><div style='display:flex;justify-content:space-between;"
            "font-size:0.8rem;opacity:0.75'><span>Fewer</span><span>More</span></div>"
        )
    st.caption("Each dot is an invented community. Point at a dot to see its count.")

with st.container():
    if background == "Google Maps" and google_key:
        st.iframe(
            _google_map_html(
                google_key,
                _heat_png(pts[["lon", "lat", "weight"]]),
                pts[["community", "label", "lat", "lon"]],
            ),
            height=500,
            alt=f"Google map of Australia showing {legend_title.lower()} around the invented "
            "trial communities, as a heat overlay with a dot for each community",
        )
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
    if background != "Google Maps":
        st.pydeck_chart(
            pdk.Deck(
                layers=layers,
                initial_view_state=pdk.ViewState(latitude=-26.0, longitude=134.0, zoom=3.35),
                map_provider="carto" if street else None,
                map_style="light" if street else None,
                tooltip={"text": "{community}\n{label}"},
            ),
            height=500,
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
