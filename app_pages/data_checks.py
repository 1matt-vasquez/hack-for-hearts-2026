"""Silver: flag communities going quiet and data that cannot be trusted. Each rule is one
sentence a non-technical person can check. A flag is a prompt to ask, never a verdict."""

import pandas as pd
import streamlit as st

from app.core.silver import community_months, quiet_flags, trust_flags
from app.core.trial import data_checks
from app.ui import (
    as_percent,
    data_dir,
    folder_stamp,
    percent_column,
    series_chart,
    trial_hl7_counts,
)

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "trial_tests" not in tables:
    st.info(
        "This page needs the organisers' trial data: choose **Trial data** in the sidebar.",
        icon=":material/folder_open:",
    )
    st.stop()

tests = tables["trial_tests"]


@st.cache_data(show_spinner=False)
def _months(tests: pd.DataFrame) -> pd.DataFrame:
    """Community months, complete months only: an unfinished last month always looks quiet."""
    cm = community_months(tests)
    end = tests["visit_date"].max().normalize()
    return cm[cm["month"] + pd.offsets.MonthEnd(0) <= end]


cm = _months(tests)
st.caption(
    "Prompts for a health service to ask about, not verdicts. Each community is compared "
    "with its own history, and each clinic with the program's own standard. Listed by date "
    "and name, never ranked."
)

st.subheader("Communities going quiet", anchor=False)
st.markdown(
    "**Rules**, each against the community's own usual month (the median of its last six "
    "months with any tests):\n"
    "1. **No tests at all** in a month, when the community usually runs some.\n"
    "2. **Fewer than a third** of its usual tests, when it usually runs at least six."
)
quiet = quiet_flags(cm)
with st.container(horizontal=True):
    st.metric("Quiet months flagged", f"{len(quiet):,}", border=True)
    st.metric("Communities with a quiet month", f"{quiet['community'].nunique():,}", border=True)
st.dataframe(
    quiet.rename(
        columns={
            "community": "Community",
            "month": "Month",
            "rule": "Rule",
            "value": "Tests that month",
            "expected": "Usual tests",
        }
    ),
    hide_index=True,
    column_config={"Month": st.column_config.DateColumn(format="MMM YYYY")},
    alt="Months where a community ran far fewer tests than its own usual, by date",
)

names = sorted(cm["community"].dropna().unique())
default = quiet["community"].iloc[0] if len(quiet) else names[0]
with st.sidebar:
    st.subheader("Community", anchor=False)
    pick = st.selectbox(
        "See one community's own tests each month", names, index=names.index(default)
    )
st.markdown(f"**{pick}: tests each month**")
own = cm[cm["community"] == pick][["month", "tests"]].assign(series="Tests")
flagged = quiet[quiet["community"] == pick]["month"]
if len(flagged):
    own = pd.concat(
        [own, own[own["month"].isin(flagged)].assign(series="Flagged month")], ignore_index=True
    )
series_chart(
    own,
    "month",
    "tests",
    "series",
    alt=f"Tests each month in {pick}, with {len(flagged)} quiet months marked",
)
if len(flagged):
    st.caption(
        f"Flagged in {pick}: " + ", ".join(m.strftime("%b %Y") for m in sorted(flagged)) + "."
    )
st.caption(
    "A quiet month can mean fewer people came in, staff were away, the analyser was down, or "
    "records were not entered. Only the clinic can say which."
)

st.subheader("Data that needs a second look", anchor=False)
st.markdown(
    "**Rule:** an analyser or a community is flagged only when its problem rate is clearly "
    "above the program's own rate (its 95% range sits wholly above it), so small numbers are "
    "not flagged on chance alone."
)
trust = trust_flags(tests, tables.get("gas_poct_runs"))
if trust.empty:
    st.success("Nothing stands out above the program's own rates.")
else:
    st.dataframe(
        as_percent(trust, ["value", "expected"]).rename(
            columns={
                "where": "Where",
                "rule": "What we noticed",
                "value": "Rate here",
                "expected": "Program rate",
                "count": "Count",
            }
        ),
        hide_index=True,
        column_config={"Rate here": percent_column(), "Program rate": percent_column()},
        alt="Analysers and communities whose problem rate is clearly above the program's rate",
    )

st.subheader("Problems across the whole dataset", anchor=False)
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
    alt="Data problems across the whole dataset, how many, and how the app handles them",
)
