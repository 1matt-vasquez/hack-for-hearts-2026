"""Silver: did point-of-care testing make a difference? A fair comparison, said plainly."""

import pandas as pd
import streamlit as st

from app.core.silver import arf_after_positives, community_months, did_same_day, event_study
from app.ui import pct

tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
if "trial_tests" not in tables:
    st.info(
        "This page needs the organisers' trial data: choose **Trial data** in the sidebar.",
        icon=":material/folder_open:",
    )
    st.stop()


@st.cache_data(show_spinner="Comparing communities...")
def _compare(tests: pd.DataFrame) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    cm = community_months(tests)
    return did_same_day(cm), event_study(cm, window=12), cm


tests = tables["trial_tests"]
res, es, cm = _compare(tests)
n_started = int(cm.loc[cm["ever"], "community_id"].nunique())
n_never = int(cm.loc[~cm["ever"], "community_id"].nunique())

st.caption(
    "Communities got point-of-care testing at different times. We compare, month by month, "
    "communities that had it with communities that did not have it yet, in the same months. "
    "That takes out the wet season and anything else that changed for everyone."
)
if res["months"] == 0:
    st.info(
        "Not enough positive results in both groups in the same months to compare fairly. "
        "We would rather show nothing than a misleading number."
    )
    st.stop()

st.subheader("Positive results treated on the day", anchor=False)
with st.container(horizontal=True):
    st.metric("With point-of-care testing", pct(res["live_share"]), border=True)
    st.metric("Same communities, before it started", pct(res["before_share"]), border=True)
    st.metric("Communities that never had it", pct(res["never_share"]), border=True)
    st.metric(
        "Difference, same months",
        f"+{res['effect'] * 100:.0f} points",
        border=True,
        help=f"95% range {res['low'] * 100:.0f} to {res['high'] * 100:.0f} points, from "
        f"re-sampling whole communities. Based on {res['months']} months with enough positive "
        "results in both groups.",
    )

with st.container(border=True):
    st.markdown(
        f"**In plain English:** in the same months, communities with point-of-care testing "
        f"treated about **{res['effect'] * 100:.0f} more in every 100 positive results on the "
        f"day** than communities that did not have it yet (likely between "
        f"{res['low'] * 100:.0f} and {res['high'] * 100:.0f}). The jump happens in the month "
        f"testing starts, which is what we would expect if the faster result is the cause. "
        f"Compared: {n_started} communities that started at different times, and {n_never} "
        "that never had it."
    )

st.subheader("What happened when testing started", anchor=False)
st.caption(
    "Each community lined up on the month its point-of-care testing started (month 0). "
    "Months before are its own 'before'."
)
chart = es.assign(same_day_share=es["same_day_share"].where(es["positives"] >= 20))
st.echarts_chart(
    {
        "tooltip": {"trigger": "axis", "valueFormatter": "percent"},
        "grid": {"containLabel": True, "left": 8, "right": 16},
        "dataset": {"source": chart[["months_since_start", "same_day_share"]]},
        "xAxis": {
            "type": "value",
            "name": "Months since point-of-care testing started",
            "nameLocation": "middle",
            "nameGap": 28,
            "min": -12,
            "max": 12,
        },
        "yAxis": {"type": "value", "min": 0, "max": 1, "axisLabel": {"formatter": "percent"}},
        "series": [
            {
                "type": "line",
                "encode": {"x": "months_since_start", "y": "same_day_share"},
                "showSymbol": True,
                "markLine": {
                    "symbol": "none",
                    "data": [{"xAxis": 0}],
                    "label": {"formatter": "Testing starts"},
                },
            }
        ],
    },
    alt="Share of positive results treated the same day, by months before and after each "
    "community started point-of-care testing: about a quarter before, about two thirds after",
)

st.subheader("And acute rheumatic fever?", anchor=False)
arf = arf_after_positives(
    tests, tables.get("arf_episodes", pd.DataFrame(columns=["preceding_gas_visit_id"]))
)
st.dataframe(
    arf.assign(
        range=[f"{lo:.1f}–{hi:.1f}" for lo, hi in zip(arf["low"], arf["high"], strict=True)]
    )[["group", "positives", "arf_after", "per_1000", "range"]].rename(
        columns={
            "group": "Group",
            "positives": "Positive tests",
            "arf_after": "ARF afterwards",
            "per_1000": "Per 1,000 positives",
            "range": "95% range",
        }
    ),
    hide_index=True,
    column_config={"Per 1,000 positives": st.column_config.NumberColumn(format="%.1f")},
    alt="ARF episodes that followed a positive Strep A test, per 1,000 positives, with and "
    "without point-of-care testing",
)
st.warning(
    "Too few to tell. Only a few dozen ARF episodes link back to a Strep A test, the ranges "
    "overlap, and ARF can follow months later, beyond the end of the data. We make no claim "
    "about ARF.",
    icon=":material/info:",
)

with st.expander("What else could explain the change, and what would make us surer"):
    st.markdown(
        """
- **Other explanations.** Communities that started first may differ (size, staffing,
  remoteness); clinics may have changed other things at the same time; recording of
  treatment dates may have improved with the new workflow.
- **Why we still trust the direction.** The jump lines up with each community's own start
  month, at different calendar times, while communities without it stayed flat.
- **To be surer:** treatment records checked against clinic notes; staffing and outreach
  changes over the same months; a longer follow-up for ARF; and the communities' own view of
  what changed.
- **Synthetic data.** The size of the effect is made up by the dataset's script. This page
  shows how a health service could check its own program, not a finding about any place.
"""
    )
