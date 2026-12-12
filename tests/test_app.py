"""Headless smoke tests of every page with Streamlit's AppTest (no browser needed)."""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

ENTRY = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")
PAGES = {
    "app_pages/dashboard.py": "Dashboard",
    "app_pages/impact.py": "What's working",
    "app_pages/data_checks.py": "Data quality",
    "app_pages/heat_map.py": "Where to look",
    "app_pages/record.py": "Record a test (offline)",
    "app_pages/data.py": "Data",
    "app_pages/where_when.py": "Where & when",
    "app_pages/compare_tests.py": "Compare tests",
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


def test_home_is_clinic_dashboard():
    at = _app()
    assert "Dashboard" in _titles(at)


@pytest.mark.parametrize("path,title", PAGES.items())
def test_every_page_renders(path, title):
    at = _app()
    at.switch_page(path).run()
    assert not at.exception, at.exception
    assert title in _titles(at)


def test_sidebar_uses_only_the_organisers_data():
    at = _app()
    assert not any(sc.key == "data_source" for sc in at.segmented_control)  # no sample/upload
    assert not at.get("file_uploader")
    assert not any(sb.key == "active_table" for sb in at.selectbox)  # dashboard: no table picker
    at.switch_page("app_pages/data.py").run()  # Explore pages pick a table
    options = at.selectbox(key="active_table").options
    assert options[0] == "trial_tests"
    assert {"gas_tests", "gas_visits", "communities"} <= set(options)
    assert any("perth-ai/hack-for-hearts-data" in c.value for c in at.sidebar.caption)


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
    small = places["Results"] < 1000
    assert small.any()
    assert places.loc[small, "Positive"].isna().all() and places.loc[small, "Rate"].isna().all()
    assert places["Results"].notna().all()


def test_no_page_triages_people():
    """Ground rule: no diagnosing or triaging patients. There is no per-row flagging page."""
    assert not (Path(ENTRY).parent / "app_pages/model.py").exists()


def test_compare_tests_shows_sensitivity():
    at = _app()
    at.switch_page("app_pages/data.py").run()
    at.selectbox(key="active_table").select("gas_tests").run()
    at.switch_page("app_pages/compare_tests.py").run()
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert "Sensitivity" in labels and "Specificity" in labels


def test_floating_chat_answers_common_questions():
    at = _app()  # the chat floats on every page, starting with the dashboard
    assert any("not live ai" in c.value.lower() for c in at.caption)
    at.chat_input(key="float_input").set_value("Where should we send support?").run()
    assert not at.exception, at.exception
    replies = [m for m in at.chat_message if m.name == "assistant"]
    assert replies and "not ranked" in replies[-1].markdown[0].value


# --- review fixes: the default "positive" choice must give the true rate ---


@pytest.fixture
def app_with_csv(tmp_path, monkeypatch):
    """The app reading one made-up CSV (as if it were the data folder)."""

    def make(name: str, data: bytes) -> AppTest:
        (tmp_path / name).write_bytes(data)
        monkeypatch.setenv("DATA_DIR", str(tmp_path))
        return _app()

    return make


def _overall_rate(at: AppTest) -> str:
    return next(m.value for m in at.metric if m.label == "Overall positive rate")


def test_mixed_yes_no_encodings_default_to_true_rate(app_with_csv):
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
    at = app_with_csv("mixed.csv", f"site,result\n{rows}\n".encode())
    at.switch_page("app_pages/where_when.py").run()
    assert not at.exception
    assert _overall_rate(at) == "50%"


def test_zero_one_outcome_with_blanks_defaults_to_true_rate(app_with_csv):
    rows = "\n".join(f"{'AB'[i % 2]},{[1, 0, 0, ''][i % 4]}" for i in range(120))
    at = app_with_csv("binary.csv", f"site,result\n{rows}\n".encode())
    at.switch_page("app_pages/where_when.py").run()
    assert not at.exception
    assert _overall_rate(at) == "33%"


def test_where_when_explains_unreadable_dates(app_with_csv):
    # A real date column, but 60% blank: too few dates to draw a trend.
    when = [f"2026-01-{i % 28 + 1:02d}" if i % 5 < 2 else "" for i in range(40)]
    rows = "\n".join(f"{'AB'[i % 2]},{when[i]},{['Yes', 'No'][i % 2]}" for i in range(40))
    at = app_with_csv("dates.csv", f"site,when,result\n{rows}\n".encode())
    at.switch_page("app_pages/where_when.py").run()
    assert not at.exception
    infos = " ".join(i.value for i in at.info)
    assert "couldn't read" in infos.lower() and "when" in infos


def test_data_folder_loads_any_tables(tmp_path, monkeypatch):
    (tmp_path / "gas_visits.csv").write_text("visit_id,community_id\nV1,C1\nV2,C2\nV3,C1\n")
    (tmp_path / "communities.csv").write_text("community_id,region\nC1,North\nC2,South\n")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    at = _app()
    at.switch_page("app_pages/data.py").run()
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
    at.switch_page("app_pages/dashboard.py").run()
    assert not at.exception, at.exception
    text = " ".join([i.value for i in at.info] + [c.value for c in at.caption])
    assert "synthetic" in text.lower() and "tests" in text
    labels = [m.label for m in at.metric]
    assert "Positive rate" in labels and "Positives treated same day" in labels
    at.segmented_control(key="dash_level").set_value("Community").run()
    at.selectbox(key="dash_community").select("Alpha").run()
    assert not at.exception, at.exception


def test_dashboard_without_trial_data_explains(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    at = _app()
    at.switch_page("app_pages/dashboard.py").run()
    assert not at.exception
    assert any("missing" in i.value for i in at.info)


@pytest.mark.parametrize("page", ["app_pages/impact.py", "app_pages/data_checks.py"])
def test_silver_pages_on_tiny_trial(tmp_path, monkeypatch, page):
    _write_tiny_trial(tmp_path)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    at = _app()
    at.switch_page(page).run()
    assert not at.exception, at.exception


def test_silver_pages_explain_without_trial_data(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    at = _app()
    for page in ("app_pages/impact.py", "app_pages/data_checks.py"):
        at.switch_page(page).run()
        assert not at.exception
        assert any("trial data" in i.value for i in at.info)


def test_every_modelled_program_renders():
    at = _app()
    at.switch_page("app_pages/impact.py").run()
    assert not at.exception, at.exception
    picker = at.selectbox(key="program_pick")
    assert len(picker.options) == 6
    for option in picker.options:
        at.selectbox(key="program_pick").select(option).run()
        assert not at.exception, f"{option}: {at.exception}"
    reporting = next(o for o in picker.options if "Reporting" in o)
    at.selectbox(key="program_pick").select(reporting).run()
    assert any("not in disease" in w.value for w in at.warning)


def test_record_offline_then_sync_updates_dashboard(monkeypatch):
    import app.core.offline as offline

    monkeypatch.setattr(offline, "is_online", lambda *a, **k: True)
    at = _app()
    before = len(at.session_state["tables"]["trial_tests"])
    at.switch_page("app_pages/record.py").run()
    assert not at.exception, at.exception
    at.toggle(key="work_offline").set_value(True).run()
    at.button[0].click().run()  # Save (form submit)
    assert not at.exception, at.exception
    assert any("Waiting to sync: 1" in s.value for s in at.subheader)
    sync_button = next(b for b in at.button if "Sync" in b.label)
    assert sync_button.disabled  # offline: can't sync
    at.toggle(key="work_offline").set_value(False).run()
    next(b for b in at.button if "Sync" in b.label).click().run()
    assert not at.exception, at.exception
    assert any("Waiting to sync: 0" in s.value for s in at.subheader)
    assert len(at.session_state["tables"]["trial_tests"]) == before + 1


def test_heat_map_every_show_option_renders():
    at = _app()
    at.switch_page("app_pages/heat_map.py").run()
    assert not at.exception, at.exception
    radio = at.radio(key="map_show")
    for option in radio.options:
        at.radio(key="map_show").set_value(option).run()
        assert not at.exception, f"{option}: {at.exception}"


def test_heat_map_find_a_community_renders():
    at = _app()
    at.switch_page("app_pages/heat_map.py").run()
    at.radio(key="map_show").set_value("positives").run()
    box = at.selectbox(key="map_focus_positives")
    box.select(box.options[0]).run()
    assert not at.exception, at.exception


def test_heat_map_has_no_background_switch_and_whole_number_predictions():
    at = _app()
    at.switch_page("app_pages/heat_map.py").run()
    assert not any(sc.key == "map_background" for sc in at.segmented_control)
    at.radio(key="map_show").set_value("positives").run()
    # the data's last complete month is Nov 2025, so the predictions are Dec 2025 to Feb 2026
    at.select_slider(key="map_when_positives").set_value(pd.Timestamp("2026-02-01")).run()
    assert not at.exception, at.exception
    total = next(m.value for m in at.metric if m.label.startswith("Predicted positives"))
    assert "." not in total


def test_heat_map_prediction_panel_and_group_check():
    at = AppTest.from_file(ENTRY, default_timeout=180)
    at.run()
    at.switch_page("app_pages/heat_map.py").run()
    at.radio(key="map_show").set_value("positives").run()
    # the data's last complete month is Nov 2025, so the predictions are Dec 2025 to Feb 2026
    at.select_slider(key="map_when_positives").set_value(pd.Timestamp("2026-02-01")).run()
    assert not at.exception, at.exception
    labels = [m.label for m in at.metric]
    assert "Feature model: typical miss" in labels
    at.button(key="group_check").click().run()
    assert not at.exception, at.exception
    assert any("Feature group" in d.value.columns for d in at.dataframe)


def test_heat_map_layers_and_time_slider():
    at = _app()
    at.switch_page("app_pages/heat_map.py").run()
    for layer in ("Numbers", "Heat", "Both"):
        at.segmented_control(key="map_layers").set_value(layer).run()
        assert not at.exception, f"{layer}: {at.exception}"
    at.radio(key="map_show").set_value("positives").run()
    slider = at.select_slider(key="map_when_positives")
    assert slider.options[0] == "All time"
    assert slider.options[-1] == "Feb 2026 (predicted)"
    assert slider.options[1] == "Jan 2023"  # the first month of data
    slider.set_value(pd.Timestamp("2023-01-01")).run()
    assert not at.exception, at.exception


def test_heat_map_positive_rate_shows_percent():
    at = _app()
    at.switch_page("app_pages/heat_map.py").run()
    at.radio(key="map_show").set_value("rate").run()
    total = next(m.value for m in at.metric if m.label.startswith("Positive rate"))
    assert total.endswith("%")


def test_heat_map_opens_on_first_predicted_month():
    at = _app()
    at.switch_page("app_pages/heat_map.py").run()
    assert at.radio(key="map_show").value == "positives"
    when = at.select_slider(key="map_when_positives")
    future = [o for o in when.options if "predicted" in str(o)]
    assert len(future) == 3  # the slider reaches three months ahead
    assert at.metric and any(m.label.startswith("Predicted positives") for m in at.metric)


def test_floating_chat_clear_empties_it():
    at = _app()
    at.chat_input(key="float_input").set_value("When is Strep A busiest?").run()
    assert any(m.name == "assistant" for m in at.chat_message)
    at.button(key="float_clear").click().run()
    assert not at.exception, at.exception
    assert not at.chat_message
