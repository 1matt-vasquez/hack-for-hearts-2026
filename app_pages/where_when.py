import streamlit as st

from app.core.data import positive_label_guess
from app.core.insights import hotspots, rate_by_group, trend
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
    "Where are positive results concentrating, and is it changing over time? "
    "Pick the columns that hold the place, the date and the result."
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
        "Minimum tests per place",
        min_value=1,
        max_value=1000,
        value=10,
        step=1,
        key="ww_min_n",
        help="Places with fewer tests are shown but never flagged as hotspots.",
    )

rates = rate_by_group(df, place, outcome, positive=positive, min_n=int(min_n))
total_n = int(rates["n"].sum())
total_pos = int(rates["positives"].sum())
overall = total_pos / total_n if total_n else 0.0
hot = hotspots(rates, overall, min_n=int(min_n))

with st.container(horizontal=True):
    st.metric(
        "Results counted",
        f"{total_n:,}",
        border=True,
        help="Rows with a blank result are left out.",
    )
    st.metric("Positive", f"{total_pos:,}", border=True)
    st.metric("Overall positive rate", pct(overall), border=True)
    st.metric("Hotspots flagged", len(hot), border=True)

st.subheader(f"Positive rate by {place}", anchor=False)
rate_alt = f"Positive rate by {place}"
if len(rates):
    rate_alt += f"; highest is {rates['group'].iloc[0]} at {pct(rates['rate'].iloc[0])}"
bar_chart(
    rates.head(30),
    "group",
    "rate",
    horizontal=True,
    percent=True,
    alt=rate_alt,
)

st.subheader("Hotspots", anchor=False)
st.caption(
    f"Flagged when a place has at least {int(min_n)} results and its 95% interval sits above "
    f"the overall rate ({pct(overall)}), or its rate is at least 1.5 times the overall rate."
)
table = rates.assign(
    Hotspot=rates["group"].isin(hot["group"]).map({True: "Yes", False: "No"}),
    **{
        "95% interval": [
            f"{lo * 100:.0f}–{hi * 100:.0f}%"
            for lo, hi in zip(rates["rate_low"], rates["rate_high"], strict=True)
        ]
    },
)[["group", "n", "positives", "rate", "95% interval", "Hotspot"]].rename(
    columns={"group": "Place", "n": "Results", "positives": "Positive", "rate": "Rate"}
)
table = as_percent(table, ["Rate"])
hot_table = table[table["Hotspot"] == "Yes"]
if hot_table.empty:
    st.success("No place stands out from the overall rate.", icon=":material/check_circle:")
st.dataframe(
    hot_table if not hot_table.empty else table.head(10),
    hide_index=True,
    key="hotspot_table",
    column_config={"Rate": percent_column()},
    alt="Places flagged as hotspots, with counts, rates and 95% intervals",
)
with st.expander("All places"):
    st.dataframe(
        table,
        hide_index=True,
        column_config={"Rate": percent_column()},
        alt=f"Every {place} with its positive rate",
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
    if hot_table.shape[0]:
        top = hot_table["Place"].iloc[0]
        t_top = trend(
            df[df[place].astype("string") == top],
            date,
            outcome,
            positive=positive,
            freq="W" if freq_label == "Week" else "MS",
        )
        if t_top is not None:
            st.caption(f"Top hotspot: {top}")
            line_chart(
                t_top,
                "period",
                "rate",
                percent=True,
                alt=f"Positive rate per {freq_label.lower()} in {top}",
            )

lat = columns_with(df, ["latitude"])
lon = columns_with(df, ["longitude"])
if lat and lon:
    st.subheader("Map", anchor=False)
    st.caption(
        "One point per place (the average location of its rows). Larger points have "
        "more results; red points are hotspots. Needs an internet connection for the map."
    )
    points = (
        df.groupby(df[place].astype("string"))[[lat[0], lon[0]]]
        .mean()
        .join(rates.set_index("group")[["n"]])
        .reset_index(names="place")
        .dropna()
    )
    points["hot"] = points["place"].isin(hot["group"])
    points["size"] = 2000 + points["n"] / max(1, points["n"].max()) * 18000
    points["color"] = points["hot"].map({True: "#C2410C", False: "#0F6E6E"})
    st.map(
        points,
        latitude=lat[0],
        longitude=lon[0],
        size="size",
        color="color",
        alt=f"Map of places; {len(hot)} hotspots shown in red",
    )
