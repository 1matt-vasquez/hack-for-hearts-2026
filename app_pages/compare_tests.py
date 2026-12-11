import pandas as pd
import streamlit as st

from app.core.data import positive_label_guess
from app.core.insights import agreement
from app.ui import column_select, columns_with, positive_name, require_table, value_select, with_ci

name, df = require_table()
st.caption(
    "How well does a quick test (for example a 15-minute point-of-care test) agree with a "
    "reference test (for example the lab)? Rows missing either result are left out."
)

binary_cols = columns_with(df, ["binary"])
if len(binary_cols) < 2:
    st.info("This table needs two yes/no result columns to compare.")
    st.stop()

with st.container(border=True):
    left, right = st.columns(2)
    with left:
        quick = column_select(
            "Quick test column",
            df,
            ["binary"],
            key="ct_quick",
            prefer=["poc", "rapid", "quick", "point"],
        )
        pos_quick = value_select(
            "Positive value (quick test)",
            df[quick],
            positive_label_guess(df[quick]),
            "ct_pos_quick",
        )
    with right:
        ref = column_select(
            "Reference test column",
            df,
            ["binary"],
            key="ct_ref",
            prefer=["lab", "reference", "culture", "pcr", "gold"],
            avoid=[quick],
        )
        pos_ref = value_select(
            "Positive value (reference)", df[ref], positive_label_guess(df[ref]), "ct_pos_ref"
        )

if quick is None or ref is None:
    st.stop()
if quick == ref:
    st.info("Pick two different columns.")
    st.stop()

result = agreement(df, quick, ref, pos_quick, pos_ref)
if result["n"] == 0:
    st.warning("No rows have both results.")
    st.stop()

with st.container(horizontal=True):
    st.metric(
        "Sensitivity",
        with_ci(result["sensitivity"]),
        border=True,
        help="Of the people the reference says are positive, how many the quick test "
        "also called positive. Low sensitivity means missed infections.",
    )
    st.metric(
        "Specificity",
        with_ci(result["specificity"]),
        border=True,
        help="Of the people the reference says are negative, how many the quick test "
        "correctly called negative. Low specificity means unnecessary treatment.",
    )
    st.metric(
        "Agreement",
        with_ci(result["agreement"]),
        border=True,
        help="Share of rows where both tests gave the same answer.",
    )
st.caption(f"Based on {result['n']:,} rows with both results. Ranges are 95% intervals.")

st.subheader("Two-by-two table", anchor=False)
table = pd.DataFrame(
    {
        "": [f"Quick test: {positive_name(pos_quick)}", "Quick test: other"],
        f"Reference: {positive_name(pos_ref)}": [result["tp"], result["fn"]],
        "Reference: other": [result["fp"], result["tn"]],
    }
)
st.dataframe(
    table,
    hide_index=True,
    alt=f"{result['tp']} true positives, {result['fn']} missed, "
    f"{result['fp']} false alarms, {result['tn']} true negatives",
)

with st.container(horizontal=True):
    st.metric(
        "Positive predictive value",
        with_ci(result["ppv"]),
        border=True,
        help="When the quick test says positive, how often the reference agrees.",
    )
    st.metric(
        "Negative predictive value",
        with_ci(result["npv"]),
        border=True,
        help="When the quick test says negative, how often the reference agrees.",
    )

st.subheader("By group", anchor=False)
group = column_select(
    "Break down by",
    df,
    ["category", "binary"],
    key="ct_group",
    optional=True,
    prefer=["remote", "community", "site", "region"],
)
if group:
    rows = []
    for g, part in df.groupby(df[group].astype("string")):
        r = agreement(part, quick, ref, pos_quick, pos_ref)
        rows.append(
            {
                group: g,
                "Rows": r["n"],
                "Sensitivity": with_ci(r["sensitivity"]),
                "Specificity": with_ci(r["specificity"]),
            }
        )
    st.dataframe(
        pd.DataFrame(rows), hide_index=True, alt=f"Sensitivity and specificity for each {group}"
    )
    st.caption("Small groups have wide intervals; don't read much into them.")
