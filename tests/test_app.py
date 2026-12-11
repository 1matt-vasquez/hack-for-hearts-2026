"""Headless smoke tests of every page with Streamlit's AppTest (no browser needed)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ENTRY = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")
PAGES = {
    "app_pages/data.py": "Data",
    "app_pages/where_when.py": "Where & when",
    "app_pages/compare_tests.py": "Compare tests",
    "app_pages/model.py": "Model",
    "app_pages/ask.py": "Ask",
    "app_pages/about.py": "About",
}


@pytest.fixture(autouse=True)
def no_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


def _app() -> AppTest:
    at = AppTest.from_file(ENTRY, default_timeout=60)
    at.run()
    assert not at.exception
    return at


def _titles(at: AppTest) -> list[str]:
    return [t.value for t in at.title]


def test_home_is_data_page():
    at = _app()
    assert "Data" in _titles(at)
    assert at.dataframe  # the sample table preview


@pytest.mark.parametrize("path,title", PAGES.items())
def test_every_page_renders(path, title):
    at = _app()
    at.switch_page(path).run()
    assert not at.exception, at.exception
    assert title in _titles(at)


def test_upload_csv_becomes_active_table():
    at = _app()
    at.segmented_control(key="data_source").set_value("Upload CSVs").run()
    csv = b"site;date;result\nA;2026-01-02;Positive\nB;2026-01-03;Negative\n"
    at.get_by_key("uploads").upload("clinic_tests.csv", csv).run()
    assert not at.exception
    assert at.selectbox(key="active_table").value == "clinic_tests"


def test_where_when_flags_hotspots():
    at = _app()
    at.switch_page("app_pages/where_when.py").run()
    assert not at.exception
    hot = at.dataframe[0].value  # the hotspot table is the first table on the page
    assert {"Community 03", "Community 08"} <= set(hot["Place"])


def test_compare_tests_shows_sensitivity():
    at = _app()
    at.switch_page("app_pages/compare_tests.py").run()
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert "Sensitivity" in labels and "Specificity" in labels


def test_model_page_trains():
    at = _app()
    at.selectbox(key="active_table").select("patient_register").run()
    at.switch_page("app_pages/model.py").run()
    at.selectbox(key="model_target").select("high_risk").run()
    at.button(key="train").click().run()
    assert not at.exception, at.exception
    assert any(m.label.startswith("ROC AUC") for m in at.metric)
    assert at.session_state["model_run"] is not None


def test_ask_without_key_falls_back():
    at = _app()
    at.switch_page("app_pages/ask.py").run()
    assert "Data summary" in at.code[0].value
    at.chat_input[0].set_value("What stands out?").run()
    assert not at.exception
    replies = [m for m in at.chat_message if m.name == "assistant"]
    assert replies and "No API key set." in replies[-1].markdown[0].value


# --- review fixes: the default "positive" choice must give the true rate ---


def _upload(at: AppTest, name: str, data: bytes) -> None:
    at.segmented_control(key="data_source").set_value("Upload CSVs").run()
    at.get_by_key("uploads").upload(name, data).run()


def _overall_rate(at: AppTest) -> str:
    return next(m.value for m in at.metric if m.label == "Overall positive rate")


def test_mixed_yes_no_encodings_default_to_true_rate():
    words = [
        "Positive",
        "Negative",
        "POS",
        "NEG",
        "Y",
        "N",
        "yes",
        "no",
        "Detected",
        "Not detected",
    ]
    rows = "\n".join(f"{'AB'[i % 2]},{words[i % 10]}" for i in range(200))
    at = _app()
    _upload(at, "mixed.csv", f"site,result\n{rows}\n".encode())
    at.switch_page("app_pages/where_when.py").run()
    assert not at.exception
    assert _overall_rate(at) == "50%"


def test_zero_one_outcome_with_blanks_defaults_to_true_rate():
    rows = "\n".join(f"{'AB'[i % 2]},{[1, 0, 0, ''][i % 4]}" for i in range(120))
    at = _app()
    _upload(at, "binary.csv", f"site,result\n{rows}\n".encode())
    at.switch_page("app_pages/where_when.py").run()
    assert not at.exception
    assert _overall_rate(at) == "33%"


def test_where_when_explains_unreadable_dates():
    # A real date column, but 60% blank: too few dates to draw a trend.
    when = [f"2026-01-{i % 28 + 1:02d}" if i % 5 < 2 else "" for i in range(40)]
    rows = "\n".join(f"{'AB'[i % 2]},{when[i]},{['Yes', 'No'][i % 2]}" for i in range(40))
    at = _app()
    _upload(at, "dates.csv", f"site,when,result\n{rows}\n".encode())
    at.switch_page("app_pages/where_when.py").run()
    assert not at.exception
    infos = " ".join(i.value for i in at.info)
    assert "couldn't read" in infos.lower() and "when" in infos


def test_same_table_name_from_upload_needs_retraining():
    at = _app()
    at.switch_page("app_pages/model.py").run()
    at.button(key="train").click().run()
    assert at.session_state["model_run"] is not None
    sample = (Path(ENTRY).parent / "data/sample/strep_a_tests.csv").read_bytes()
    _upload(at, "strep_a_tests.csv", sample)
    at.switch_page("app_pages/model.py").run()
    assert not at.exception
    assert any("another table" in i.value for i in at.info)
