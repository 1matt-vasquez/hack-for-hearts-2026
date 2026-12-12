"""Bronze: one page a clinic manager can read in a minute. Tests, positivity and time to
treatment over time, for a region or one community, with a plain-English read-out and the data
problems shown openly. No ranking of places: you pick one place and see its own story."""

import pandas as pd
import streamlit as st

from app.core.trial import data_checks, monthly_summary, readout
from app.ui import data_dir, folder_stamp, pct, series_chart, trial_hl7_counts

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "trial_tests" not in tables:
    st.info(
        "This page needs the organisers' trial data. Put the data repo in `data/raw/` "
        "(or set `DATA_DIR`), then choose **Trial data** in the sidebar.",
        icon=":material/folder_open:",
    )
    st.stop()

tests = tables["trial_tests"]
st.caption(
    "For a clinic manager: how much Strep A testing is happening, what it finds, and how fast "
    "positive results are treated. Pick a region or one community to see its own story."
)

ALL = "All communities"
with st.container(border=True, horizontal=True, vertical_alignment="bottom"):
    level = st.segmented_control(
        "Show", ["Region", "Community"], default="Region", required=True, key="dash_level"
    )
    col = "region" if level == "Region" else "community"
    places = [ALL, *sorted(tests[col].dropna().astype(str).unique())]
    place = st.selectbox(level, places, key=f"dash_{col}")
    min_n = st.number_input(
        "Hide rates for months with fewer than",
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
last = complete.iloc[-1]
month_name = last["month"].strftime("%B %Y")

st.subheader("In plain English", anchor=False)
with st.container(border=True):
    st.markdown(readout(summary, place=place, min_n=int(min_n)))

st.subheader(f"{month_name} at a glance", anchor=False)
with st.container(horizontal=True):
    st.metric("Tests", f"{int(last['tests']):,}", border=True)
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
        "Positives with no treatment recorded",
        f"{int(last['positives'] - last['pos_treated']):,}",
        border=True,
        help="A missed treatment or a missing record. Either is worth a check.",
    )

st.subheader("Tests each month", anchor=False)
series_chart(
    by_type,
    "month",
    "tests",
    "test_type",
    kind="bar",
    stack=True,
    alt=f"Strep A tests each month in {place}, split into point-of-care and lab culture",
)

st.subheader("Positive rate", anchor=False)
rate = summary.assign(
    positivity=summary["positivity"].where(summary["valid"] >= min_n),
    series="Positive rate",
)
series_chart(
    rate,
    "month",
    "positivity",
    "series",
    percent=True,
    alt=f"Share of usable Strep A results that were positive each month in {place}",
)
hidden = int((summary["valid"] < min_n).sum())
if hidden:
    st.caption(f"{hidden} month(s) with fewer than {int(min_n)} usable results are left blank.")

st.subheader("Time to treatment", anchor=False)
st.caption(
    "Share of positive results treated on the day of the visit, by test type. Point-of-care "
    "results arrive in under two hours; lab culture takes days."
)
same_day = by_type.assign(
    same_day_share=by_type["same_day_share"].where(by_type["positives"] >= min_n)
)
series_chart(
    same_day,
    "month",
    "same_day_share",
    "test_type",
    percent=True,
    alt=f"Share of positive results treated the same day each month in {place}, by test type",
)
st.caption(f"Months with fewer than {int(min_n)} positive results of a type are left blank.")
turnaround = view.groupby("test_type")["result_turnaround_hours"].median()
with st.container(horizontal=True):
    for name, hours in turnaround.items():
        shown = f"{hours:.1f} hours" if hours < 48 else f"{hours / 24:.1f} days"
        st.metric(f"Typical time to result: {name}", shown, border=True)

st.subheader("Can this data be trusted?", anchor=False)
st.caption(
    "Problems found in the data, how many, and what this page does about them. They count all "
    "communities, whatever is picked above."
)
folder = data_dir()
checks = data_checks(tables, tests, hl7=trial_hl7_counts(str(folder), folder_stamp(folder)))
st.dataframe(
    pd.DataFrame(checks).rename(
        columns={
            "check": "Check",
            "count": "How many",
            "why": "Why it matters",
            "handled": "What we did",
        }
    ),
    hide_index=True,
    column_config={"How many": st.column_config.NumberColumn(format="localized")},
    alt="Data problems found, how many, why they matter and how the page handles them",
)
st.caption(
    "Synthetic data from the organisers. Decision support for a health service: a person checks "
    "every number before acting. It does not judge any person or community."
)
