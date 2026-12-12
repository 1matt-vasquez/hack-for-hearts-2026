"""Silver: did point-of-care testing make a difference? A fair comparison, said plainly."""

import pandas as pd
import streamlit as st

from app.core.programs import program_comparison, program_options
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
def _untreated(tests: pd.DataFrame) -> dict:
    return did_same_day(community_months(tests), col="pos_untreated")


@st.cache_data(show_spinner="Comparing communities...")
def _compare(tests: pd.DataFrame) -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    cm = community_months(tests)
    return did_same_day(cm), event_study(cm, window=12), cm


tests = tables["trial_tests"]
res, es, cm = _compare(tests)
n_started = int(cm.loc[cm["ever"], "community_id"].nunique())
n_never = int(cm.loc[~cm["ever"], "community_id"].nunique())

st.markdown(
    "**Did point-of-care testing help, and did the six modelled programs make a difference?**"
)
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

st.subheader("Positive results never treated", anchor=False)
miss = _untreated(tests)
with st.container(horizontal=True):
    st.metric("With point-of-care testing", pct(miss["live_share"]), border=True)
    st.metric("Same communities, before it started", pct(miss["before_share"]), border=True)
    st.metric("Communities that never had it", pct(miss["never_share"]), border=True)
    st.metric(
        "Difference, same months",
        f"{miss['effect'] * 100:+.0f} points",
        border=True,
        help=f"95% range {miss['low'] * 100:+.0f} to {miss['high'] * 100:+.0f} points.",
    )
st.markdown(
    f"**The testing gap:** with lab culture the result comes days later, and some people with "
    f"Strep A are never brought back for treatment. With point-of-care testing, about "
    f"**{abs(miss['effect']) * 100:.0f} fewer in every 100 positives** went untreated, in the "
    f"same months (likely between {abs(miss['high']) * 100:.0f} and "
    f"{abs(miss['low']) * 100:.0f})."
)
st.caption(
    "What this data does not show: the expert told us clinics often treat everyone without a "
    "result. In this dataset about 14% of negative results were treated both before and after "
    "point-of-care testing, so we make no claim about fewer unneeded injections."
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

st.subheader("The modelled programs", anchor=False)
st.caption(
    "The dataset also includes six made-up programs that started in some regions on a set "
    "date (initiatives.csv). For each, we compare the program's regions in the years before "
    "and after it started with regions that did not have it, over the same years. The start "
    "year itself is left out."
)


@st.cache_data(show_spinner="Comparing regions...")
def _program(tables_key: str, initiative_id: str) -> dict:
    del tables_key  # cache key only
    return program_comparison(st.session_state["tables"], initiative_id)


needed = {"initiatives", "monthly_counts", "population", "adherence_summary", "patients"}
if not needed <= set(tables):
    st.info("The programs need the register tables (initiatives, monthly counts, population).")
else:
    options = program_options(tables)
    with st.sidebar:
        st.subheader("Modelled program", anchor=False)
        pick = st.selectbox(
            "Program", list(options), format_func=lambda k: options[k], key="program_pick"
        )
    st.markdown(f"**{options[pick]}** (pick another in the sidebar)")
    prog = _program(str(len(tables["monthly_counts"])), pick)
    better_low = prog["effect_on"] != "adherence"  # fewer ARF cases is better
    years_b = f"{prog['before'][0]}–{prog['before'][1]}"
    years_a = f"{prog['after'][0]}–{prog['after'][1]}"
    unit = prog["unit"]
    with st.container(horizontal=True):
        st.metric(
            f"Program regions, {years_b} → {years_a}",
            f"{prog['program_before']:.0f} → {prog['program_after']:.0f}",
            border=True,
            help=f"{unit}. Regions: {', '.join(prog['regions'])}.",
        )
        st.metric(
            "Other regions, same years",
            f"{prog['comparison_before']:.0f} → {prog['comparison_after']:.0f}",
            border=True,
            help=f"{len(prog['comparison_ids'])} regions without this program.",
        )
        st.metric(
            "Difference the program made",
            f"{prog['effect']:+.0f}",
            border=True,
            help=f"{unit}. 95% range {prog['low']:+.0f} to {prog['high']:+.0f}, from "
            "counting noise only.",
        )
    if prog["is_reporting"]:
        st.warning(prog["note"], icon=":material/report:")
    else:
        clear = prog["high"] < 0 or prog["low"] > 0
        helped = (prog["effect"] < 0) == better_low
        if clear and helped:
            verdict = "**Likely a real improvement.**"
        elif clear:
            verdict = "**Likely a real change, in the wrong direction.**"
        else:
            verdict = "**Can't tell from this data:** the range includes no change."
        st.markdown(
            f"{verdict} In {', '.join(prog['regions'])}, the measure moved by "
            f"{prog['effect']:+.0f} more than in other regions over the same years "
            f"({unit}; likely between {prog['low']:+.0f} and {prog['high']:+.0f})."
        )
    lines = prog["series"]
    st.caption(f"Each year: {unit}.")
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis", "valueFormatter": "%.0f"},
            "legend": {"top": 0},
            "grid": {"containLabel": True, "left": 8, "right": 16, "top": 36},
            "dataset": {
                "source": lines.pivot(index="year", columns="group", values="value").reset_index()
            },
            "xAxis": {
                "type": "value",
                "min": int(lines["year"].min()),
                "max": int(lines["year"].max()),
            },
            "yAxis": {"type": "value"},
            "series": [
                {
                    "type": "line",
                    "name": g,
                    "encode": {"x": "year", "y": g},
                    "showSymbol": True,
                    **(
                        {
                            "markLine": {
                                "symbol": "none",
                                "data": [{"xAxis": prog["start"]}],
                                "label": {"formatter": "Program starts"},
                            }
                        }
                        if g == "Program regions"
                        else {}
                    ),
                }
                for g in ("Program regions", "Comparison regions")
            ],
        },
        alt=f"{unit} each year in the program's regions and in other regions, with the "
        f"{prog['name']} start year marked",
    )
    notes = [
        "Regions start from different levels, so look at the change, not the height.",
        "The range covers counting noise only; with one or two program regions, the real "
        "uncertainty is wider.",
    ]
    if prog["excluded"]:
        notes.append(
            f"Left out of the comparison: {len(prog['excluded'])} regions where another program "
            "on the same measure (or a reporting change) started in these years."
        )
    st.caption(" ".join(notes))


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
