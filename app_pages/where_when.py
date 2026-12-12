import streamlit as st

from app.core.data import positive_label_guess
from app.core.insights import rate_by_group, trend
from app.ui import (
    as_percent,
    bar_chart,
    column_select,
    columns_with,
    line_chart,
    pct,
    percent_column,
    require_table,
    value_select,
)

name, df = require_table()
st.caption(
    "How much testing is happening in each place, and how are results changing over time? "
    "A service view: places are listed by name, never ranked, and small numbers are hidden."
)

with st.container(border=True):
    left, middle, right = st.columns(3)
    with left:
        place = column_select(
            "Place column",
            df,
            ["category", "binary"],
            key="ww_place",
            prefer=["community", "place", "site", "clinic", "region", "town", "location"],
        )
    with middle:
        date = column_select(
            "Date column (optional)",
            df,
            ["date"],
            key="ww_date",
            optional=True,
            prefer=["date", "time", "week", "month"],
        )
    with right:
        outcome = column_select(
            "Result column",
            df,
            ["binary", "category"],
            key="ww_outcome",
            prefer=["lab", "result", "positive", "outcome", "test"],
            avoid=[place],
        )

if place is None or outcome is None:
    st.info("This table needs at least one category column (a place) and one result column.")
    st.stop()
if place == outcome:
    st.info("Pick different columns for the place and the result.")
    st.stop()

with st.container(horizontal=True, vertical_alignment="bottom"):
    positive = value_select(
        "Value that counts as positive", df[outcome], positive_label_guess(df[outcome]), "ww_pos"
    )
    min_n = st.number_input(
        "Hide results for places with fewer than",
        min_value=1,
        max_value=1000,
        value=10,
        step=1,
        key="ww_min_n",
        help="Small numbers can identify people, so places below this show their test count "
        "but no positives or rate.",
    )

rates = rate_by_group(df, place, outcome, positive=positive, min_n=int(min_n))
total_n = int(rates["n"].sum())
total_pos = int(rates["positives"].sum())
overall = total_pos / total_n if total_n else 0.0

with st.container(horizontal=True):
    st.metric(
        "Results counted",
        f"{total_n:,}",
        border=True,
        help="Rows with a blank result are left out.",
    )
    st.metric("Positive", f"{total_pos:,}", border=True)
    st.metric("Overall positive rate", pct(overall), border=True)
    st.metric("Places", f"{len(rates):,}", border=True)

st.subheader(f"Tests by {place}", anchor=False)
bar_chart(
    rates.head(40),
    "group",
    "n",
    horizontal=True,
    alt=f"Number of results for each {place}, listed by name",
)

st.subheader(f"Results by {place}", anchor=False)
st.caption(
    f"Listed by name, not ranked. Places with fewer than {int(min_n)} results show only their "
    "test count. Ranges are 95% intervals."
)
shown = rates.assign(
    positives=rates["positives"].astype("Int64").mask(rates["suppressed"]),
    rate=rates["rate"].mask(rates["suppressed"]),
    **{
        "95% interval": [
            None if hide else f"{lo * 100:.0f}–{hi * 100:.0f}%"
            for lo, hi, hide in zip(
                rates["rate_low"], rates["rate_high"], rates["suppressed"], strict=True
            )
        ]
    },
)[["group", "n", "positives", "rate", "95% interval"]].rename(
    columns={"group": "Place", "n": "Results", "positives": "Positive", "rate": "Rate"}
)
st.dataframe(
    as_percent(shown, ["Rate"]),
    hide_index=True,
    key="place_table",
    column_config={"Rate": percent_column()},
    alt=f"Results, positives and positive rate for each {place}, listed by name",
)

st.subheader("Over time", anchor=False)
freq_label = st.segmented_control(
    "Period", ["Month", "Week"], default="Month", required=True, key="ww_freq"
)
t = trend(df, date, outcome, positive=positive, freq="W" if freq_label == "Week" else "MS")
if t is None and date is None:
    st.info("Pick a date column to see the trend over time.")
elif t is None:
    st.info(f"Couldn't read enough dates in '{date}' (need at least half the rows) for a trend.")
else:
    line_chart(
        t,
        "period",
        "rate",
        percent=True,
        alt=f"Positive rate per {freq_label.lower()} across all places",
    )
    line_chart(
        t,
        "period",
        "n",
        alt=f"Number of results per {freq_label.lower()} across all places",
    )

lat = columns_with(df, ["latitude"])
lon = columns_with(df, ["longitude"])
if lat and lon:
    st.subheader("Map", anchor=False)
    st.caption(
        "One point per place (the average location of its rows). Larger points have more "
        "tests; every point is the same colour. Needs an internet connection for the map."
    )
    points = (
        df.groupby(df[place].astype("string"))[[lat[0], lon[0]]]
        .mean()
        .join(rates.set_index("group")[["n"]])
        .reset_index(names="place")
        .dropna()
    )
    points["size"] = 2000 + points["n"] / max(1, points["n"].max()) * 18000
    st.map(
        points,
        latitude=lat[0],
        longitude=lon[0],
        size="size",
        color="#0F6E6E",
        alt=f"Map of {len(points)} places sized by number of tests",
    )
