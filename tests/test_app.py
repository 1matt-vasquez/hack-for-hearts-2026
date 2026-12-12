"""Headless smoke tests of every page with Streamlit's AppTest (no browser needed)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ENTRY = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")
PAGES = {
    "app_pages/data.py": "Data",
    "app_pages/where_when.py": "Where & when",
    "app_pages/compare_tests.py": "Compare tests",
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


def test_where_when_lists_places_by_name_without_ranking():
    """Ground rule: no scoring or ranking of communities."""
    at = _app()
    at.switch_page("app_pages/where_when.py").run()
    assert not at.exception
    places = at.dataframe[0].value
    assert list(places["Place"]) == sorted(places["Place"])
    assert "Hotspot" not in places.columns
    labels = [m.label for m in at.metric]
    assert not any("hotspot" in label.lower() for label in labels)


def test_where_when_hides_small_numbers():
    at = _app()
    at.switch_page("app_pages/where_when.py").run()
    at.number_input(key="ww_min_n").set_value(1000).run()
    assert not at.exception
    places = at.dataframe[0].value
    assert places["Positive"].isna().all() and places["Rate"].isna().all()
    assert places["Results"].notna().all()


def test_no_page_triages_people():
    """Ground rule: no diagnosing or triaging patients. There is no per-row flagging page."""
    assert not (Path(ENTRY).parent / "app_pages/model.py").exists()


def test_compare_tests_shows_sensitivity():
    at = _app()
    at.switch_page("app_pages/compare_tests.py").run()
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert "Sensitivity" in labels and "Specificity" in labels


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


def test_trial_data_folder_loads_by_default(tmp_path, monkeypatch):
    (tmp_path / "gas_visits.csv").write_text("visit_id,community_id\nV1,C1\nV2,C2\nV3,C1\n")
    (tmp_path / "communities.csv").write_text("community_id,region\nC1,North\nC2,South\n")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    at = _app()
    assert at.segmented_control(key="data_source").value == "Trial data"
    assert at.selectbox(key="active_table").options == ["gas_visits", "communities"]
    for page in PAGES:
        at.switch_page(page).run()
        assert not at.exception, f"{page}: {at.exception}"
