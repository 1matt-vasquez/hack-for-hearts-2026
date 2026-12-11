import numpy as np
import pandas as pd
import streamlit as st

from app.core.data import positive_label_guess
from app.core.model import (
    ModelError,
    confusion_at,
    fairness_table,
    reasons_for_row,
    shap_values,
    suggest_features,
    train_baselines,
)
from app.ui import (
    as_percent,
    bar_chart,
    column_select,
    disclaimer,
    pct,
    percent_column,
    require_table,
    value_select,
)

name, df = require_table()
disclaimer()
st.caption(
    "Train two simple models to predict any yes/no column, see which columns drive the "
    "prediction, why a single row was flagged, and whether it works equally well across groups."
)

with st.container(border=True):
    target = column_select(
        "What to predict",
        df,
        ["binary", "category"],
        key="model_target",
        prefer=["high_risk", "risk", "lab", "outcome", "result"],
    )
    if target is None:
        st.info("This table has no yes/no or category column to predict.")
        st.stop()
    positive = value_select(
        "Value that counts as positive", df[target], positive_label_guess(df[target]), "model_pos"
    )
    suggested = suggest_features(df, target)
    features = st.multiselect(
        "Columns to learn from",
        [c for c in df.columns if c != target],
        default=suggested,
        key=f"model_features_{name}_{target}",
        help="IDs, free text, dates, coordinates and columns that look like they're only known "
        "after the outcome are left out by default.",
    )
    train = st.button("Train models", key="train", type="primary", icon=":material/play_arrow:")

source = st.session_state.get("data_source")
signature = (source, name, target, positive, tuple(features))
if train:
    try:
        with st.spinner("Training..."):
            st.session_state["model_run"] = train_baselines(df, target, features, positive=positive)
            st.session_state["model_signature"] = signature
    except ModelError as exc:
        st.session_state["model_run"] = None
        st.error(str(exc), title="Can't train on this selection")

run = st.session_state.get("model_run")
if run is None:
    st.info("Pick what to predict and click **Train models**.", icon=":material/arrow_upward:")
    st.stop()
if st.session_state.get("model_signature", (None, None))[:2] != (source, name):
    st.info("The last model was trained on another table. Click **Train models** for this one.")
    st.stop()
if st.session_state.get("model_signature") != signature:
    st.warning("Your choices changed since the last training run. Click **Train models** again.")

st.subheader("How well it predicts", anchor=False)
st.caption(
    f"Tested on {run.metrics[next(iter(run.metrics))]['n_test']:,} held-back rows "
    "(25%). ROC AUC: 0.5 is a coin flip, 1.0 is perfect."
)
with st.container(horizontal=True):
    for model_name, m in run.metrics.items():
        st.metric(f"ROC AUC, {model_name.lower()}", f"{m['roc_auc']:.2f}", border=True)
model_name = st.segmented_control(
    "Model", list(run.models), default=list(run.models)[0], required=True, key="model_choice"
)
threshold = st.slider(
    "Flag when the predicted chance is at least",
    0.05,
    0.95,
    0.5,
    0.05,
    key="model_threshold",
    help="Lower catches more true cases but flags more people who turn out fine.",
)
c = confusion_at(run.y_test, run.proba[model_name], threshold)
caught = c["tp"] / max(1, c["tp"] + c["fn"])
precision = c["tp"] / max(1, c["tp"] + c["fp"])
with st.container(horizontal=True):
    st.metric("Flagged", f"{c['tp'] + c['fp']:,}", border=True)
    st.metric("True cases caught (recall)", pct(caught), border=True)
    st.metric("Flags that were right (precision)", pct(precision), border=True)
    st.metric("Missed true cases", f"{c['fn']:,}", border=True)

st.subheader("What drives the prediction", anchor=False)
with st.spinner("Explaining..."):
    values, columns, _rows = shap_values(run, model_name, max_rows=200)
importance = (
    pd.DataFrame({"column": columns, "impact": np.abs(values).mean(axis=0)})
    .sort_values("impact", ascending=False)
    .head(15)
)
bar_chart(
    importance,
    "column",
    "impact",
    horizontal=True,
    fmt="%.2f",
    alt=f"Columns ranked by impact on the prediction; top is {importance['column'].iloc[0]}",
)
st.caption(
    "Average size of each column's push on the prediction (SHAP values). "
    "This shows what the model uses, not what causes the outcome."
)

st.subheader("Why was this row flagged?", anchor=False)
scored = run.X_test.assign(chance=run.proba[model_name]).sort_values("chance", ascending=False)
positions = {idx: i for i, idx in enumerate(run.X_test.index)}
row_label = st.selectbox(
    "Row (highest predicted chance first)",
    scored.index[:50],
    format_func=lambda i: f"Row {i}: {scored.loc[i, 'chance']:.0%} predicted chance",
    key="model_row",
)
reasons = reasons_for_row(run, model_name, positions[row_label], top_k=3)
flag = "Flagged" if scored.loc[row_label, "chance"] >= threshold else "Not flagged"
st.markdown(f"**{flag}** at the current threshold. Main reasons:")
st.markdown("\n".join(f"- {r}" for r in reasons))
actual = "positive" if run.y_test.loc[row_label] == 1 else "negative"
st.caption(f"Actual outcome for this held-back row: {actual}.")

st.subheader("Fairness across groups", anchor=False)
group = column_select(
    "Compare groups by",
    df,
    ["category", "binary"],
    key="model_group",
    prefer=["remote", "region", "sex", "community", "age"],
)
if group:
    fair = fairness_table(run, model_name, df[group], threshold)
    st.dataframe(
        as_percent(fair, ["recall", "selection_rate"]).rename(
            columns={
                "group": group,
                "n": "Test rows",
                "recall": "True cases caught",
                "selection_rate": "Share flagged",
            }
        ),
        hide_index=True,
        column_config={
            "True cases caught": percent_column(),
            "Share flagged": percent_column(),
        },
        alt=f"Recall and share flagged for each {group}",
    )
    spread = fair["recall"].max() - fair["recall"].min()
    if pd.notna(spread) and spread > 0.15:
        st.warning(
            f"True cases caught differs by {spread:.0%} between groups. Check whether "
            "a group is being missed before anyone relies on this."
        )
    st.caption("Groups with few test rows give unreliable numbers.")
