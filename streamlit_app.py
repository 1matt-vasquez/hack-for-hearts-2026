"""Hack for Hearts base app: entry point. Run with `uv run streamlit run streamlit_app.py`."""

import streamlit as st

from app.demo_chat import NOTE, render
from app.ui import sidebar_data_picker

st.set_page_config(layout="wide", page_icon=":material/favorite:")

page = st.navigation(
    {
        "": [
            st.Page(
                "app_pages/dashboard.py",
                title="Dashboard",
                icon=":material/monitor_heart:",
                default=True,
                help="Tests, positive rate and time to treatment each month, for a region or one "
                "community, with a plain-English read-out and the data problems shown openly.",
            ),
            st.Page(
                "app_pages/heat_map.py",
                title="Where to look",
                icon=":material/map:",
                help="Where Strep A positives are above each place's own usual, this month and "
                "predicted for the next three. Works without internet (no background map).",
            ),
            st.Page(
                "app_pages/impact.py",
                title="What's working",
                icon=":material/query_stats:",
                help="Did point-of-care testing speed up treatment? Communities that had it "
                "against communities that did not have it yet, in the same months.",
            ),
            st.Page(
                "app_pages/data_checks.py",
                title="Data quality",
                icon=":material/fact_check:",
                help="Communities going quiet against their own history, and data that needs a "
                "second look. Prompts to ask about, never verdicts.",
            ),
        ],
        "More": [
            st.Page(
                "app_pages/record.py",
                title="Record a test (offline)",
                icon=":material/cloud_off:",
                help="Offline mode: record a test with no connection; it syncs to the shared "
                "store when the connection is back, never counted twice.",
            ),
            st.Page(
                "app_pages/about.py",
                title="About",
                icon=":material/info:",
                help="The problem, who it's for, the impact story and how community data "
                "sovereignty is respected.",
            ),
            st.Page(
                "app_pages/data.py",
                title="Data",
                icon=":material/table_view:",
                help="Load the sample or your own CSVs and see their shape, column types, "
                "missing values and quick charts. Works with any columns.",
            ),
            st.Page(
                "app_pages/where_when.py",
                title="Where & when",
                icon=":material/location_on:",
                help="Tests and results by place and over time. Places are listed by name, never "
                "ranked, and small numbers are hidden.",
            ),
            st.Page(
                "app_pages/compare_tests.py",
                title="Compare tests",
                icon=":material/compare_arrows:",
                help="How well a quick test agrees with a reference test: sensitivity, "
                "specificity and agreement with 95% intervals.",
            ),
        ],
    },
    position="top",
)

EXPLORE = {"Data", "Where & when", "Compare tests"}
sidebar_data_picker(show_tables=page.title in EXPLORE)
st.title(page.title, icon=page.icon, anchor=False)
page.run()

# The demo chat floats in the bottom-right corner of every page.
if "trial_tests" in st.session_state.get("tables", {}):
    st.html(
        "<style>.st-key-floating_chat{position:fixed;bottom:22px;right:28px;z-index:999;"
        "width:auto}</style>"
    )
    with st.container(key="floating_chat"):
        with st.popover("Ask the data", icon=":material/forum:", type="primary"):
            with st.container(width=380):
                st.caption(NOTE)
                render(st.session_state["tables"], prefix="float", max_height=430)
