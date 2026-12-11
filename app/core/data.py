"""Load any CSV, infer what each column is, and profile it. No Streamlit imports here."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd

Role = Literal[
    "id", "date", "numeric", "binary", "category", "text", "latitude", "longitude", "empty"
]

SAMPLE_DIR = Path(__file__).resolve().parents[2] / "data" / "sample"

TRUE_WORDS = {
    "positive",
    "pos",
    "yes",
    "y",
    "1",
    "1.0",
    "true",
    "t",
    "detected",
    "present",
    "+",
}
FALSE_WORDS = {
    "negative",
    "neg",
    "no",
    "n",
    "0",
    "0.0",
    "false",
    "f",
    "not detected",
    "absent",
    "-",
}
# Text that is shaped like a date: 2026-01-05, 05/01/2026, 5 Jan 2026, Jan 5 2026.
DATE_SHAPE = (
    r"^\s*(?:\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}"
    r"|\d{1,2}\s+[A-Za-z]{3,9}\.?\s+\d{2,4}"
    r"|[A-Za-z]{3,9}\.?\s+\d{1,2},?\s+\d{2,4})"
)
LAT_NAMES = {"lat", "latitude", "lat_dd", "y_lat"}
LON_NAMES = {"lon", "lng", "long", "longitude", "lon_dd", "x_lon"}


class DataLoadError(Exception):
    """Raised with a plain-language message when a file can't be read as a table."""


def _to_bytes(source: bytes | str | Path | io.IOBase) -> bytes:
    if isinstance(source, bytes):
        return source
    if hasattr(source, "getvalue"):  # Streamlit UploadedFile, BytesIO
        return cast(Any, source).getvalue()
    if hasattr(source, "read"):
        return cast(Any, source).read()
    return Path(source).read_bytes()


def _decode(raw: bytes) -> str:
    if not raw.strip():
        raise DataLoadError("The file is empty.")
    if b"\x00" in raw:
        raise DataLoadError("This doesn't look like a text CSV file (it contains binary data).")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def _sniff_delimiter(text: str) -> str:
    sample = text[:8192]
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def load_csv(source: bytes | str | Path | io.IOBase, name: str = "") -> pd.DataFrame:
    """Read a CSV from bytes, a path or an uploaded file, whatever its encoding or delimiter."""
    label = f" '{name}'" if name else ""
    text = _decode(_to_bytes(source))
    try:
        df = pd.read_csv(io.StringIO(text), sep=_sniff_delimiter(text))
    except (pd.errors.ParserError, pd.errors.EmptyDataError, ValueError) as exc:
        raise DataLoadError(f"Couldn't read{label} as a table: {exc}") from exc
    if df.shape[1] == 0:
        raise DataLoadError(f"No columns found in{label}.")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def load_sample_tables() -> dict[str, pd.DataFrame]:
    """The bundled synthetic sample tables, keyed by file stem."""
    return {p.stem: load_csv(p, p.name) for p in sorted(SAMPLE_DIR.glob("*.csv"))}


def _norm(value: object) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)) or value is pd.NA:
        return None
    text = str(value).strip()
    return text or None


def to_binary(s: pd.Series, positive: str | None = None) -> pd.Series:
    """Map yes/no-like values to True/False (nullable). Blanks and unknown values become NA.

    With `positive`, that exact value is True and every other non-blank value is False.
    """
    out = []
    for value in s.tolist():
        text = _norm(value)
        if text is None:
            out.append(pd.NA)
        elif positive is not None:
            out.append(text == str(positive).strip())
        elif text.lower() in TRUE_WORDS:
            out.append(True)
        elif text.lower() in FALSE_WORDS:
            out.append(False)
        else:
            out.append(pd.NA)
    return pd.Series(pd.array(out, dtype="boolean"), index=s.index, name=s.name)


def _distinct_labels(s: pd.Series) -> list[str]:
    seen: dict[str, None] = {}
    for value in s.tolist():
        text = _norm(value)
        if text is not None:
            if isinstance(value, float) and value.is_integer():
                text = str(int(value))
            seen.setdefault(text, None)
    return list(seen)


def positive_label_guess(s: pd.Series) -> str | None:
    """Guess which value means 'positive' in a yes/no-like column, or None if unclear."""
    labels = _distinct_labels(s)
    if not 1 <= len(labels) <= 3:
        return None
    positives = [label for label in labels if label.lower() in TRUE_WORDS]
    return positives[0] if len(positives) == 1 else None


def parse_dates(s: pd.Series) -> pd.Series:
    """Parse date-like strings (day-first for Australian dates); unparseable values become NaT."""
    if pd.api.types.is_datetime64_any_dtype(s):
        return s
    if pd.api.types.is_numeric_dtype(s):
        return pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    text = s.astype("string").str.strip()
    iso = text.str.match(r"^\d{4}-\d{1,2}-\d{1,2}", na=False)
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    if iso.any():
        out[iso] = pd.to_datetime(text[iso].str[:10], errors="coerce", format="%Y-%m-%d")
    rest = ~iso & text.notna()
    if rest.any():
        out[rest] = pd.to_datetime(text[rest], errors="coerce", format="mixed", dayfirst=True)
    return out


def _infer_one(name: str, s: pd.Series) -> Role:
    non_null = s.dropna()
    if pd.api.types.is_string_dtype(s) or s.dtype == object:
        non_null = non_null[non_null.astype(str).str.strip() != ""]
    if non_null.empty:
        return "empty"

    lname = name.strip().lower()
    numeric = pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s)
    if numeric and lname in LAT_NAMES:
        return "latitude"
    if numeric and lname in LON_NAMES:
        return "longitude"

    n_unique = non_null.nunique()
    if pd.api.types.is_bool_dtype(s):
        return "binary"
    known = to_binary(non_null).notna().mean()
    if n_unique <= 3 and known >= 0.9:
        return "binary"
    if n_unique == 2 and not numeric:
        return "binary"

    if pd.api.types.is_datetime64_any_dtype(s):
        return "date"
    if not numeric:
        sample = non_null.head(500).astype(str)
        looks_like_date = sample.str.contains(DATE_SHAPE, regex=True).mean() >= 0.9
        if looks_like_date and parse_dates(sample).notna().mean() >= 0.9:
            return "date"

    unique_ratio = n_unique / len(non_null)
    if numeric:
        is_int = pd.api.types.is_integer_dtype(s) or (non_null % 1 == 0).all()
        if is_int and unique_ratio >= 0.95 and ("id" in lname.split("_") or lname.endswith("id")):
            return "id"
        return "numeric"

    mean_len = non_null.astype(str).str.len().mean()
    if unique_ratio >= 0.95 and mean_len <= 40:
        return "id"
    if unique_ratio >= 0.5 or mean_len > 40:
        return "text"
    return "category"


def infer_roles(df: pd.DataFrame) -> dict[str, Role]:
    """What each column most likely is, so pages can offer sensible choices for any schema."""
    return {col: _infer_one(col, df[col]) for col in df.columns}


def profile(df: pd.DataFrame) -> dict:
    """Shape, roles, missing values and a numeric summary."""
    missing = df.isna().sum()
    rows = len(df)
    missing_df = pd.DataFrame(
        {
            "column": list(df.columns),
            "missing": missing.to_numpy(),
            "pct": (missing / rows * 100).round(1).to_numpy() if rows else 0.0,
        }
    )
    numeric = df.select_dtypes("number")
    summary = numeric.describe().T if not numeric.empty and rows else pd.DataFrame()
    return {
        "rows": rows,
        "cols": df.shape[1],
        "missing": missing_df,
        "roles": infer_roles(df),
        "numeric_summary": summary,
    }
