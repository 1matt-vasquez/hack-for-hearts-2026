"""Shared Streamlit pieces: the sidebar data picker, banners, column pickers and charts.

Business logic lives in app/core (no Streamlit there); this module is only presentation.
"""

from __future__ import annotations

import os
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from app.core.data import (
    DEFAULT_DATA_DIR,
    DataLoadError,
    Role,
    distinct_labels,
    infer_roles,
    is_yes_no,
    load_csv,
    load_folder_tables,
    load_sample_tables,
)
from app.core.trial import count_duplicate_hl7, is_trial, trial_tests

TRIAL = "Trial data"
SAMPLE = "Sample (synthetic)"
UPLOAD = "Upload CSVs"
DISCLAIMER = "Decision support on synthetic data, not a diagnosis."


@st.cache_data(show_spinner=False)
def _sample_tables() -> dict[str, pd.DataFrame]:
    tables = load_sample_tables()
    return dict(sorted(tables.items(), key=lambda kv: -len(kv[1])))  # largest first


def data_dir() -> Path:
    """Folder holding the organisers' CSVs: $DATA_DIR, else data/raw."""
    return Path(os.environ.get("DATA_DIR") or DEFAULT_DATA_DIR)


@st.cache_data(show_spinner="Loading the trial data...", max_entries=4)
def _folder_tables(folder: str, stamp: float) -> dict[str, pd.DataFrame]:
    del stamp  # only part of the cache key, so edited files reload
    tables = load_folder_tables(Path(folder))
    tables = dict(sorted(tables.items(), key=lambda kv: -len(kv[1])))  # largest first
    if is_trial(tables):  # the organisers' trial: one joined row per test comes first
        tables = {"trial_tests": trial_tests(tables), **tables}
    return tables


@st.cache_data(show_spinner=False, max_entries=4)
def trial_hl7_counts(folder: str, stamp: float) -> tuple[int, int] | None:
    """(messages, duplicates) in the analyser's HL7 file, if the data folder has one."""
    del stamp
    path = next(Path(folder).rglob("gas_poct_hl7_messages.txt"), None)
    return count_duplicate_hl7(path) if path else None


def folder_stamp(folder: Path) -> float:
    return max((p.stat().st_mtime for p in folder.rglob("*.csv")), default=0.0)


@st.cache_data(show_spinner=False, max_entries=20)
def _parse_upload(raw: bytes, name: str) -> pd.DataFrame:
    return load_csv(raw, name)


@st.cache_data(show_spinner=False, max_entries=20)
def cached_roles(df: pd.DataFrame) -> dict[str, Role]:
    return infer_roles(df)


def sidebar_data_picker() -> None:
    """Choose sample or uploaded tables and the active table. Stores them in session state."""
    with st.sidebar:
        st.subheader("Data", anchor=False)
        folder = data_dir()
        has_trial = folder.is_dir() and any(folder.rglob("*.csv"))
        options = [TRIAL, SAMPLE, UPLOAD] if has_trial else [SAMPLE, UPLOAD]
        source = st.segmented_control(
            "Data source", options, default=options[0], required=True, key="data_source"
        )
        tables: dict[str, pd.DataFrame] = {}
        if source == TRIAL:
            try:
                tables = _folder_tables(str(folder), folder_stamp(folder))
            except DataLoadError as exc:
                st.error(str(exc), title=f"Couldn't read the data in {folder}")
        elif source == UPLOAD:
            files = st.file_uploader(
                "CSV files",
                type=["csv", "txt"],
                accept_multiple_files=True,
                key="uploads",
                help="Any columns work. Files stay in this browser session.",
            )
            for f in files or []:
                name = f.name.rsplit(".", 1)[0]
                try:
                    tables[name] = _parse_upload(f.getvalue(), f.name)
                except DataLoadError as exc:
                    st.error(str(exc), title=f"Couldn't read {f.name}")
            if not tables:
                st.info("Upload one or more CSV files to start.")
        else:
            tables = _sample_tables()

        st.session_state["tables"] = tables
        if tables:
            st.selectbox("Active table", list(tables), key="active_table")
        st.caption("Synthetic data only. Never upload real patient data to a hosted demo.")


def active_table() -> tuple[str, pd.DataFrame] | None:
    tables: dict[str, pd.DataFrame] = st.session_state.get("tables", {})
    name = st.session_state.get("active_table")
    if not tables:
        return None
    if name not in tables:
        name = next(iter(tables))
    return name, tables[name]


def require_table() -> tuple[str, pd.DataFrame]:
    """The active table, or stop the page with a friendly prompt."""
    picked = active_table()
    if picked is None:
        st.info("Choose the sample data or upload a CSV in the sidebar.", icon=":material/upload:")
        st.stop()
    source = st.session_state.get("data_source")
    if source == TRIAL:
        st.caption(":material/science: The organisers' synthetic trial data. It is made up.")
    elif source != UPLOAD:
        synthetic_banner()
    return picked


def synthetic_banner() -> None:
    st.caption(":material/science: Showing the bundled synthetic sample data. It is made up.")


def disclaimer() -> None:
    st.warning(DISCLAIMER, icon=":material/medical_information:")


def columns_with(df: pd.DataFrame, roles: Iterable[Role]) -> list[str]:
    wanted = set(roles)
    return [c for c, r in cached_roles(df).items() if r in wanted]


def column_select(
    label: str,
    df: pd.DataFrame,
    roles: Iterable[Role],
    key: str,
    optional: bool = False,
    prefer: Iterable[str] = (),
    help: str | None = None,
    avoid: Iterable[str | None] = (),
) -> str | None:
    """A selectbox of columns with the given roles.

    The default is the first column whose name contains a `prefer` word, skipping `avoid`.
    """
    options = columns_with(df, roles)
    if not options:
        return None
    skip = {a for a in avoid if a}
    candidates = [i for i, c in enumerate(options) if c not in skip] or [0]
    index = candidates[0]
    for word in prefer:
        match = [i for i in candidates if word in options[i].lower()]
        if match:
            index = match[0]
            break
    if optional:
        return st.selectbox(
            label,
            [None, *options],
            index=index + 1,
            key=key,
            help=help,
            format_func=lambda c: "None" if c is None else c,
        )
    return st.selectbox(label, options, index=index, key=key, help=help)


AUTO = "Auto (yes/no words)"


def value_select(label: str, s: pd.Series, default: str | None, key: str) -> str | None:
    """Pick which value of a column counts as 'positive'. None means Auto.

    Auto reads every yes/no spelling (Positive/POS/Y/yes/1/Detected...) and leaves anything
    else blank, so it's the default for yes/no columns, where a single value would undercount.
    """
    values = sorted(distinct_labels(s))[:50]
    options = ([AUTO] if is_yes_no(s) else []) + values
    if not options:
        options = [AUTO]
    index = 0 if options[0] == AUTO else (options.index(default) if default in options else 0)
    choice = st.selectbox(
        label,
        options,
        index=index,
        key=key,
        help="Auto counts every yes/no spelling (Positive, POS, Y, yes, 1, Detected...) "
        "and treats anything else, such as Pending, as blank.",
    )
    return None if choice == AUTO else choice


def positive_name(choice: str | None) -> str:
    return "positive" if choice is None else choice


def pct(x: float | None) -> str:
    return "n/a" if x is None else f"{x * 100:.0f}%"


def as_percent(df: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    """0-1 shares to 0-100 so tables can show whole percentages ('58%')."""
    out = df.copy()
    for c in columns:
        out[c] = out[c] * 100
    return out


def percent_column() -> Any:
    """Table column showing whole percentages, for values already scaled by as_percent."""
    return st.column_config.NumberColumn(format="%.0f%%")


def with_ci(metric: tuple[float, float, float] | None) -> str:
    if metric is None:
        return "n/a"
    value, low, high = metric
    return f"{value * 100:.0f}% ({low * 100:.0f}–{high * 100:.0f}%)"


# ---------- charts (ECharts, theme-aware) ----------


def bar_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    alt: str,
    horizontal: bool = False,
    percent: bool = False,
    fmt: str | None = None,
) -> None:
    """Bar chart. Default number format: percent for 0-1 shares, otherwise whole numbers."""
    fmt = fmt or ("percent" if percent else "%,d")
    value_axis = {"type": "value", "axisLabel": {"formatter": fmt}}
    cat_axis = {"type": "category"}
    data = df[[x, y]].copy()
    data[x] = data[x].astype(str)
    if horizontal:
        data = data.iloc[::-1]  # largest at the top
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis", "valueFormatter": fmt},
            "dataset": {"source": data},
            "xAxis": value_axis if horizontal else cat_axis,
            "yAxis": cat_axis if horizontal else value_axis,
            "grid": {"containLabel": True, "left": 8, "right": 16},
            "series": [
                {"type": "bar", "encode": {"x": y, "y": x} if horizontal else {"x": x, "y": y}}
            ],
        },
        height=max(220, 60 + 22 * len(data)) if horizontal else "content",
        alt=alt,
    )


def line_chart(df: pd.DataFrame, x: str, y: str, alt: str, percent: bool = False) -> None:
    fmt = "percent" if percent else "%,d"
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis", "valueFormatter": fmt},
            "dataset": {"source": df[[x, y]]},
            "xAxis": {"type": "time"},
            "yAxis": {"type": "value", "axisLabel": {"formatter": fmt}},
            "series": [{"type": "line", "encode": {"x": x, "y": y}, "showSymbol": True}],
        },
        alt=alt,
    )


def series_chart(
    df: pd.DataFrame,
    x: str,
    y: str,
    series: str,
    alt: str,
    kind: str = "line",
    stack: bool = False,
    percent: bool = False,
    fmt: str | None = None,
) -> None:
    """One line or bar per value of `series`, over a time `x`. Gaps stay gaps."""
    fmt = fmt or ("percent" if percent else "%,d")
    wide = df.pivot_table(index=x, columns=series, values=y, aggfunc="first").reset_index()
    names = [c for c in wide.columns if c != x]
    st.echarts_chart(
        {
            "tooltip": {"trigger": "axis", "valueFormatter": fmt},
            "legend": {"top": 0},
            "grid": {"containLabel": True, "left": 8, "right": 16, "top": 36},
            "dataset": {"source": wide},
            "xAxis": {"type": "time"},
            "yAxis": {"type": "value", "axisLabel": {"formatter": fmt}},
            "series": [
                {
                    "type": kind,
                    "name": str(n),
                    "encode": {"x": x, "y": n},
                    **({"stack": "total"} if stack else {}),
                    **({"showSymbol": True, "connectNulls": False} if kind == "line" else {}),
                }
                for n in names
            ],
        },
        alt=alt,
    )


def histogram(s: pd.Series, alt: str, bins: int = 20) -> None:
    clean = pd.to_numeric(s, errors="coerce").dropna()
    if clean.empty:
        st.info("No numeric values to plot.")
        return
    counts = pd.cut(clean, bins=min(bins, max(1, clean.nunique())), include_lowest=True)
    table = counts.value_counts(sort=False).reset_index()
    table.columns = ["range", "count"]
    table["range"] = table["range"].map(lambda iv: f"{iv.left:.3g}–{iv.right:.3g}")
    bar_chart(table, "range", "count", alt=alt)
