import pandas as pd
import streamlit as st

from app.core.data import parse_dates, profile
from app.ui import bar_chart, cached_roles, histogram, line_chart, require_table

name, df = require_table()
info = profile(df)
roles = cached_roles(df)

st.caption(f"Table **{name}**. Column types are inferred automatically; check them below.")

with st.container(horizontal=True):
    st.metric("Rows", f"{info['rows']:,}", border=True)
    st.metric("Columns", info["cols"], border=True)
    cells = max(1, info["rows"] * info["cols"])
    st.metric("Missing cells", f"{info['missing']['missing'].sum() / cells:.1%}", border=True)
    st.metric("Date columns", sum(r == "date" for r in roles.values()), border=True)

st.subheader("First rows", anchor=False)
st.dataframe(df.head(200), hide_index=True, alt=f"First rows of {name}")

st.subheader("Columns", anchor=False)
columns = info["missing"].rename(
    columns={"column": "Column", "missing": "Missing", "pct": "% missing"}
)
columns.insert(1, "Type", columns["Column"].map(roles))
columns["Distinct values"] = [df[c].nunique() for c in df.columns]
st.dataframe(
    columns,
    hide_index=True,
    column_config={
        "% missing": st.column_config.ProgressColumn(
            "% missing", min_value=0, max_value=100, format="%.0f%%"
        )
    },
    alt="Each column's inferred type, missing values and number of distinct values",
)

st.subheader("Look at one column", anchor=False)
col = st.selectbox("Column", list(df.columns), key="data_column")
role = roles[col]
st.caption(f"Inferred type: **{role}**")
if role in {"numeric", "latitude", "longitude"}:
    histogram(df[col], alt=f"Distribution of {col}")
    st.dataframe(
        df[col].describe().to_frame().T, hide_index=True, alt=f"Summary statistics of {col}"
    )
elif role == "date":
    dates = parse_dates(df[col]).dropna()
    if dates.empty:
        st.info("No readable dates in this column.")
    else:
        counts = dates.dt.to_period("M").dt.to_timestamp().value_counts().sort_index()
        line_chart(
            counts.rename_axis("month").reset_index(name="rows"),
            "month",
            "rows",
            alt=f"Rows per month by {col}",
        )
elif role in {"category", "binary"}:
    counts = df[col].astype("string").fillna("(missing)").value_counts().head(25)
    bar_chart(
        counts.rename_axis(col).reset_index(name="rows"),
        col,
        "rows",
        horizontal=True,
        alt=f"Most common values of {col}",
    )
else:
    if role == "empty":
        st.info("This column is empty.")
    else:
        st.info(
            "This column looks like an ID or free text, so it isn't charted. "
            f"It has {df[col].nunique():,} distinct values."
        )

st.download_button(
    "Download this table as CSV",
    df.to_csv(index=False).encode(),
    file_name=f"{name}.csv",
    mime="text/csv",
    icon=":material/download:",
    on_click="ignore",
)

if not isinstance(df.index, pd.RangeIndex):
    st.caption("Note: the table index is ignored.")
