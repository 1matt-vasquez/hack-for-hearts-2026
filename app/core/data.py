"""Load any CSV, infer what each column is, and profile it. No Streamlit imports here."""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path
from typing import Any, Literal, cast

import pandas as pd

Role = Literal[
    "id", "date", "numeric", "binary", "category", "text", "latitude", "longitude", "empty"
]

ROOT = Path(__file__).resolve().parents[2]
SAMPLE_DIR = ROOT / "data" / "sample"
# The organisers' synthetic trial data, committed in data/trial (CC BY-NC 4.0, Interfuze).
# Falls back to data/raw (gitignored); set DATA_DIR to use any other folder.
DEFAULT_DATA_DIR = (
    ROOT / "data" / "trial" if (ROOT / "data" / "trial").is_dir() else ROOT / "data" / "raw"
)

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
    df.columns = _unique_names([str(c).strip() for c in df.columns])
    return df


def _unique_names(names: list[str]) -> list[str]:
    """Headers that only differed by spaces would collide after stripping: number repeats."""
    seen: dict[str, int] = {}
    out = []
    for name in names:
        if name in seen:
            seen[name] += 1
            name = f"{name}.{seen[name]}"
        seen.setdefault(name, 0)
        out.append(name)
    return out


def load_sample_tables() -> dict[str, pd.DataFrame]:
    """The bundled synthetic sample tables, keyed by file stem."""
    return {p.stem: load_csv(p, p.name) for p in sorted(SAMPLE_DIR.glob("*.csv"))}


def load_folder_tables(folder: Path) -> dict[str, pd.DataFrame]:
    """Every CSV under `folder` (any depth, skipping hidden folders), keyed by file stem.

    Files that share a stem are keyed by their path inside `folder` instead, e.g. "a/results".
    """
    folder = Path(folder)
    if not folder.is_dir():
        return {}
    paths = sorted(
        p
        for p in folder.rglob("*.csv")
        if not any(part.startswith(".") for part in p.relative_to(folder).parts)
    )
    stems = [p.stem for p in paths]
    tables = {}
    for p in paths:
        key = (
            p.stem if stems.count(p.stem) == 1 else p.relative_to(folder).with_suffix("").as_posix()
        )
        tables[key] = load_csv(p, p.name)
    return tables


def _norm(value: object) -> str | None:
    if value is None or (isinstance(value, float) and pd.isna(value)) or value is pd.NA:
        return None
    if isinstance(value, float) and value.is_integer():
        return str(int(value))  # 1.0 from a column with blanks reads as "1"
    text = str(value).strip()
    return text or None


def to_binary(s: pd.Series, positive: str | None = None) -> pd.Series:
    """Map yes/no-like values to True/False (nullable). Blanks and unknown values become NA.

    With `positive`, that exact value is True. In a yes/no column, other yes/no words are False
    and anything else ("Pending", "Unknown") is NA; in any other column, every other value is
    False (one value against the rest).
    """
    texts = [_norm(v) for v in s.tolist()]
    known = [t for t in texts if t is not None]
    words = TRUE_WORDS | FALSE_WORDS
    yes_no = bool(known) and sum(t.lower() in words for t in known) >= 0.9 * len(known)
    out = []
    for text in texts:
        if text is None:
            out.append(pd.NA)
        elif positive is not None:
            if text == str(positive).strip():
                out.append(True)
            elif yes_no and text.lower() not in words:
                out.append(pd.NA)
            else:
                out.append(False)
        elif text.lower() in TRUE_WORDS:
            out.append(True)
        elif text.lower() in FALSE_WORDS:
            out.append(False)
        else:
            out.append(pd.NA)
    return pd.Series(pd.array(out, dtype="boolean"), index=s.index, name=s.name)


def distinct_labels(s: pd.Series) -> list[str]:
    seen: dict[str, None] = {}
    for value in s.tolist():
        text = _norm(value)
        if text is not None:
            seen.setdefault(text, None)
    return list(seen)


def is_yes_no(s: pd.Series) -> bool:
    """True when at least 90% of the non-blank values are yes/no words (Positive, Y, 1, ...)."""
    known = s.dropna()
    return bool(len(known)) and to_binary(known).notna().mean() >= 0.9


def positive_label_guess(s: pd.Series) -> str | None:
    """Guess which value means 'positive' in a yes/no-like column, or None if unclear."""
    labels = distinct_labels(s)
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


# Column-name words that mark an identifier. Person-level IDs (URN/MRN are Australian hospital
# record numbers) are IDs even when they repeat across visits; a repeating site_id or clinic_id
# is a usable category (a place), so other *_id columns need mostly-unique values.
PERSON_WORDS = {"patient", "person", "client", "child", "pt", "subject", "participant", "case"}
ID_WORDS = {"id", "uid", "uuid", "guid"}
PERSON_ID_NAMES = {"urn", "mrn", "ur", "hrn", "ihi"}
WEAK_ID_WORDS = {"no", "num", "number", "record", "encounter", "key", "ref"}


def _name_tokens(name: str) -> set[str]:
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name.strip())  # patientId -> patient Id
    return {t for t in re.split(r"[^a-z0-9]+", spaced.lower()) if t}


def _id_by_name(name: str, unique_ratio: float) -> bool:
    tokens = _name_tokens(name)
    if tokens & PERSON_ID_NAMES or (tokens & ID_WORDS and tokens & PERSON_WORDS):
        return True
    if tokens & ID_WORDS and unique_ratio >= 0.5:
        return True
    return bool(tokens & WEAK_ID_WORDS) and unique_ratio >= 0.95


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
    unique_ratio = n_unique / len(non_null)
    if _id_by_name(name, unique_ratio):
        return "id"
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

    if numeric:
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
