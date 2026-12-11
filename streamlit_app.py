"""Hack for Hearts base app: entry point. Run with `uv run streamlit run streamlit_app.py`."""

import streamlit as st

from app.ui import sidebar_data_picker

st.set_page_config(layout="wide", page_icon=":material/favorite:")

if "model_run" not in st.session_state:
    st.session_state["model_run"] = None

page = st.navigation(
    [
        st.Page(
            "app_pages/data.py",
            title="Data",
            icon=":material/table_view:",
            default=True,
            help="Load the sample or your own CSVs and see their shape, column types, "
            "missing values and quick charts. Works with any columns.",
        ),
        st.Page(
            "app_pages/where_when.py",
            title="Where & when",
            icon=":material/location_on:",
            help="Positive rates by place and over time, with hotspots flagged when a place "
            "is clearly above the overall rate.",
        ),
        st.Page(
            "app_pages/compare_tests.py",
            title="Compare tests",
            icon=":material/compare_arrows:",
            help="How well a quick test agrees with a reference test: sensitivity, "
            "specificity and agreement with 95% intervals.",
        ),
        st.Page(
            "app_pages/model.py",
            title="Model",
            icon=":material/model_training:",
            help="Train two simple models on any yes/no column, see why a row was flagged, "
            "and check fairness across groups.",
        ),
        st.Page(
            "app_pages/ask.py",
            title="Ask",
            icon=":material/chat:",
            help="Ask Claude about a summary of the data (no rows are sent). Without an API "
            "key, copy the summary into Claude instead.",
        ),
        st.Page(
            "app_pages/about.py",
            title="About",
            icon=":material/info:",
            help="The problem, who it's for, the impact story and how community data "
            "sovereignty is respected.",
        ),
    ],
    position="top",
)

sidebar_data_picker()
st.title(page.title, icon=page.icon, anchor=False)
page.run()
