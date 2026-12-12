"""Bronze: one screen a clinic manager (or a room, on a projector) can read in a minute.
Filters live in the sidebar; the page shows four numbers, a plain-English read-out, three
charts side by side and one line on data trust. No ranking: pick a place, see its own story."""

import pandas as pd
import streamlit as st

from app.core.trial import data_checks, monthly_summary
from app.ui import data_dir, folder_stamp, pct, series_chart, trial_hl7_counts

CHART_HEIGHT = 240

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "trial_tests" not in tables:
    st.info("The organisers' dataset is missing: see the sidebar.", icon=":material/folder_open:")
    st.stop()
tests = tables["trial_tests"]

ALL = "All communities"
with st.sidebar:
    st.subheader("Filter", anchor=False)
    level = st.segmented_control(
        "Show by", ["Region", "Community"], default="Region", required=True, key="dash_level"
    )
    col = "region" if level == "Region" else "community"
    places = [ALL, *sorted(tests[col].dropna().astype(str).unique())]
    place = st.selectbox(level, places, key=f"dash_{col}")
    min_n = st.number_input(
        "Hide rates below (tests a month)",
        min_value=1,
        max_value=500,
        value=20,
        step=5,
        key="dash_min_n",
        help="Small numbers swing a lot and can identify people, so those months show counts "
        "but no rate.",
    )

view = tests if place == ALL else tests[tests[col].astype(str) == place]
if view.empty:
    st.info(f"No tests recorded for {place}.")
    st.stop()

summary = monthly_summary(view)
by_type = monthly_summary(view, by="test_type")
complete = summary[summary["complete"]] if summary["complete"].any() else summary
# Charts show complete months only: a half-finished month looks like a drop.
chart_summary = summary[summary["month"] <= complete["month"].max()]
by_type = by_type[by_type["month"] <= complete["month"].max()]
last = complete.iloc[-1]
month_name = last["month"].strftime("%B %Y")
untreated = int(last["positives"] - last["pos_treated"])

# 1. Four numbers for the latest complete month
with st.container(horizontal=True):
    st.metric(f"Tests · {month_name}", f"{int(last['tests']):,}", border=True)
    st.metric(
        "Positive rate",
        pct(last["positivity"]) if last["valid"] >= min_n else "Too few tests",
        border=True,
        help="Positive results as a share of tests with a usable result.",
    )
    st.metric(
        "Positives treated same day",
        pct(last["same_day_share"]) if last["positives"] else "No positives",
        border=True,
    )
    st.metric(
        "Positives not treated",
        f"{untreated:,}",
        border=True,
        help="A missed treatment or a missing record. Either is worth a check.",
    )

# 2. The read-out
prev = complete.iloc[-4:-1]
prev_rate = prev["positives"].sum() / max(1, prev["valid"].sum())
rate_text = (
    f"{pct(last['positivity'])} of tests positive (3 months before: {pct(prev_rate)})"
    if last["valid"] >= min_n
    else "too few tests to read a rate"
)
st.info(
    f"**{place}, {month_name}:** {int(last['tests']):,} tests, {rate_text}. "
    f"{pct(last['same_day_share'])} of positives treated the same day; {untreated:,} not "
    "treated, worth checking against clinic records.",
    icon=":material/record_voice_over:",
)

# 3. Three charts side by side
left, middle, right = st.columns(3, gap="medium")
with left:
    st.markdown("**Tests each month**")
    series_chart(
        by_type,
        "month",
        "tests",
        "test_type",
        kind="bar",
        stack=True,
        height=CHART_HEIGHT,
        alt=f"Strep A tests each month in {place}, point-of-care and lab culture stacked",
    )
with middle:
    st.markdown("**Positive rate**")
    rate = chart_summary.assign(
        positivity=chart_summary["positivity"].where(chart_summary["valid"] >= min_n),
        series="Positive rate",
    )
    series_chart(
        rate,
        "month",
        "positivity",
        "series",
        percent=True,
        height=CHART_HEIGHT,
        alt=f"Share of usable Strep A results that were positive each month in {place}",
    )
with right:
    st.markdown("**Positives treated the same day**")
    same_day = by_type.assign(
        same_day_share=by_type["same_day_share"].where(by_type["positives"] >= min_n)
    )
    series_chart(
        same_day,
        "month",
        "same_day_share",
        "test_type",
        percent=True,
        height=CHART_HEIGHT,
        alt=f"Share of positive results treated the same day each month in {place}, by test",
    )

# 4. One line on data trust
unfinished = summary[summary["month"] > complete["month"].max()]
stop_note = (
    f"{unfinished['month'].max():%B %Y} is not finished, so charts stop at {month_name} · "
    if len(unfinished)
    else ""
)
folder = data_dir()
checks = {
    c["check"]: c["count"]
    for c in data_checks(tables, tests, hl7=trial_hl7_counts(str(folder), folder_stamp(folder)))
}
with st.container(horizontal=True, vertical_alignment="center"):
    st.caption(
        f"**Data quality:** {checks.get('Analyser messages sent twice', 0):,} duplicate analyser "
        f"messages counted once · {checks.get('Point-of-care runs with no result first time', 0):,}"
        f" tests needed a repeat run · {checks.get('Swabs not collected to protocol', 0):,} swabs "
        f"off protocol · {stop_note}synthetic data, a person checks before acting."
    )
    st.page_link("app_pages/data_checks.py", label="See data quality", icon=":material/fact_check:")
