"""Headless smoke tests of every page with Streamlit's AppTest (no browser needed)."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ENTRY = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")
PAGES = {
    "app_pages/dashboard.py": "Clinic dashboard",
    "app_pages/impact.py": "Did it work?",
    "app_pages/data_checks.py": "Data checks",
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


def _write_tiny_trial(folder: Path) -> None:
    """A made-up trial in the organisers' shape: 2 communities, 60 tests over 6 months."""
    import numpy as np
    import pandas as pd

    rng = np.random.default_rng(5)
    n = 60
    visits = pd.DataFrame(
        {
            "visit_id": [f"V{i}" for i in range(n)],
            "community_id": rng.choice(["C1", "C2"], n),
            "visit_date": pd.date_range("2025-01-01", periods=n, freq="3D").strftime("%Y-%m-%d"),
        }
    )
    pos = rng.random(n) < 0.4
    tests = pd.DataFrame(
        {
            "test_id": [f"T{i}" for i in range(n)],
            "visit_id": visits["visit_id"],
            "test_type": rng.choice(["PoCT", "Laboratory culture"], n),
            "collected_according_to_protocol": "Yes",
            "result_1": np.where(pos, "Strep A detected", "Strep A not detected"),
            "result_2_if_repeat": None,
            "result_turnaround_hours": 0.7,
            "lab_culture_result": None,
        }
    )
    treatment = pd.DataFrame(
        {
            "visit_id": visits["visit_id"],
            "treated_for_gas_skin_infection": np.where(pos, "Yes", "No"),
            "days_to_treatment": np.where(pos, 0, np.nan),
        }
    )
    communities = pd.DataFrame(
        {
            "community_id": ["C1", "C2"],
            "community_name": ["Alpha", "Bravo"],
            "region_id": ["R01", "R02"],
            "poct_start_date": ["2025-02-01", None],
        }
    )
    for name, df in {
        "gas_visits": visits,
        "gas_tests": tests,
        "gas_treatment": treatment,
        "communities": communities,
    }.items():
        df.to_csv(folder / f"{name}.csv", index=False)


def test_dashboard_on_trial_data(tmp_path, monkeypatch):
    _write_tiny_trial(tmp_path)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    at = _app()
    assert (
        at.session_state["active_table"] == "trial_tests"
        or at.selectbox(key="active_table").options[0] == "trial_tests"
    )
    at.switch_page("app_pages/dashboard.py").run()
    assert not at.exception, at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Synthetic data" in text and "tests" in text
    labels = [m.label for m in at.metric]
    assert "Positive rate" in labels and "Positives treated same day" in labels
    at.segmented_control(key="dash_level").set_value("Community").run()
    at.selectbox(key="dash_community").select("Alpha").run()
    assert not at.exception, at.exception


def test_dashboard_without_trial_data_explains():
    at = _app()
    at.switch_page("app_pages/dashboard.py").run()
    assert not at.exception
    assert any("trial data" in i.value for i in at.info)


@pytest.mark.parametrize("page", ["app_pages/impact.py", "app_pages/data_checks.py"])
def test_silver_pages_on_tiny_trial(tmp_path, monkeypatch, page):
    _write_tiny_trial(tmp_path)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    at = _app()
    at.switch_page(page).run()
    assert not at.exception, at.exception


def test_silver_pages_explain_without_trial_data():
    at = _app()
    for page in ("app_pages/impact.py", "app_pages/data_checks.py"):
        at.switch_page(page).run()
        assert not at.exception
        assert any("trial data" in i.value for i in at.info)
