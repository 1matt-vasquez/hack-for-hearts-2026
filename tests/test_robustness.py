"""Throw awkward CSVs at every page: the real data on the day is unknown, so nothing may crash."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ENTRY = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")
PAGES = [
    "app_pages/dashboard.py",
    "app_pages/impact.py",
    "app_pages/data_checks.py",
    "app_pages/data.py",
    "app_pages/where_when.py",
    "app_pages/compare_tests.py",
    "app_pages/ask.py",
    "app_pages/about.py",
]
rng = np.random.default_rng(3)


def _csv(df: pd.DataFrame, **kw) -> bytes:
    return df.to_csv(index=False, **kw).encode(kw.pop("encoding", "utf-8"))


ODD_TABLES = {
    "numeric_only": _csv(pd.DataFrame(rng.normal(size=(80, 4)), columns=list("abcd"))),
    "one_row": b"site,date,result\nA,2026-01-01,Positive\n",
    "header_only": b"site,date,result\n",
    "all_nan_column": _csv(
        pd.DataFrame({"x": rng.normal(size=50), "empty": [np.nan] * 50, "y": ["Y", "N"] * 25})
    ),
    "three_classes": _csv(
        pd.DataFrame(
            {
                "age": rng.integers(1, 80, 120),
                "region": rng.choice(["north", "south"], 120),
                "severity": rng.choice(["Mild", "Moderate", "Severe"], 120),
            }
        )
    ),
    "wide": _csv(
        pd.DataFrame(rng.integers(0, 5, size=(60, 120)), columns=[f"c{i}" for i in range(120)])
    ),
    "semicolon_latin1": (
        "clinic;fecha;resultado\nSitio José;05/01/2026;Positivo\nB;06/01/2026;Negativo\n"
    ).encode("latin-1"),
    "single_class_outcome": _csv(
        pd.DataFrame(
            {"place": rng.choice(["A", "B"], 60), "result": ["Negative"] * 60, "v": range(60)}
        )
    ),
    "id_and_text": _csv(
        pd.DataFrame(
            {
                "id": [f"ID{i}" for i in range(70)],
                "notes": [f"long free text note number {i} about the visit" for i in range(70)],
                "flag": rng.choice(["Yes", "No"], 70),
            }
        )
    ),
}


@pytest.fixture(autouse=True)
def no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.mark.parametrize("name", list(ODD_TABLES))
def test_every_page_survives_odd_csv(name):
    at = AppTest.from_file(ENTRY, default_timeout=60)
    at.run()
    at.segmented_control(key="data_source").set_value("Upload CSVs").run()
    at.get_by_key("uploads").upload(f"{name}.csv", ODD_TABLES[name]).run()
    assert not at.exception, at.exception
    for page in PAGES:
        at.switch_page(page).run()
        assert not at.exception, f"{page}: {at.exception}"


def test_switching_tables_keeps_pages_alive():
    """Columns picked on one table must not break pages after switching to another."""
    at = AppTest.from_file(ENTRY, default_timeout=60)
    at.run()
    at.switch_page("app_pages/where_when.py").run()
    at.switch_page("app_pages/compare_tests.py").run()
    at.segmented_control(key="data_source").set_value("Upload CSVs").run()
    other = b"clinic,when,outcome\n" + b"".join(
        f"C{i % 3},2026-0{1 + i % 9}-01,{'Yes' if i % 4 else 'No'}\n".encode() for i in range(60)
    )
    at.get_by_key("uploads").upload("other.csv", other).run()
    assert at.selectbox(key="active_table").value == "other"
    for page in PAGES:
        at.switch_page(page).run()
        assert not at.exception, f"{page}: {at.exception}"
