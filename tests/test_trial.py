"""The organisers' linked trial tables, joined and summarised. Tiny made-up tables only."""

import pandas as pd
import pytest

from app.core.trial import (
    count_duplicate_hl7,
    data_checks,
    final_result,
    is_trial,
    monthly_summary,
    readout,
    trial_tests,
)

DETECTED = "Strep A detected"
NOT = "Strep A not detected"
INVALID = "Assay Invalid. Repeat Assay."


@pytest.fixture
def tables() -> dict[str, pd.DataFrame]:
    return {
        "gas_visits": pd.DataFrame(
            {
                "visit_id": ["V1", "V2", "V3", "V4"],
                "community_id": ["C1", "C1", "C2", "C2"],
                "visit_date": ["2023-05-01", "2024-02-10", "2024-03-01", "2025-01-20"],
            }
        ),
        "gas_tests": pd.DataFrame(
            {
                "test_id": ["T1", "T2", "T3", "T4"],
                "visit_id": ["V1", "V2", "V3", "V4"],
                "test_type": ["Laboratory culture", "PoCT", "PoCT", "PoCT"],
                "collected_according_to_protocol": ["Yes", "No", "Yes", "Yes"],
                "result_1": [NOT, INVALID, DETECTED, INVALID],
                "result_2_if_repeat": [None, DETECTED, None, INVALID],
                "result_turnaround_hours": [72.0, 0.5, 0.4, 0.6],
                "lab_culture_result": [None, DETECTED, NOT, NOT],
            }
        ),
        "gas_treatment": pd.DataFrame(
            {
                "visit_id": ["V1", "V2", "V3", "V4"],
                "treated_for_gas_skin_infection": ["No", "Yes", "No", "No"],
                "days_to_treatment": [None, 0, None, None],
            }
        ),
        "communities": pd.DataFrame(
            {
                "community_id": ["C1", "C2"],
                "community_name": ["Alpha", "Bravo"],
                "region_id": ["R01", "R02"],
                "lat": [-12.0, -13.0],
                "lon": [130.0, 131.0],
                "poct_start_date": ["2024-01-01", None],
            }
        ),
        "regions": pd.DataFrame(
            {"region_id": ["R01", "R02"], "health_region": ["NT Region A", "NT Region B"]}
        ),
    }


def test_is_trial(tables):
    assert is_trial(tables)
    assert not is_trial({"some_other_table": pd.DataFrame()})


def test_final_result_uses_repeat_then_lab(tables):
    out = final_result(tables["gas_tests"])
    # lab negative; repeat detected; first detected; two invalid runs -> lab culture
    assert out.tolist() == ["Negative", "Positive", "Positive", "Negative"]


def test_final_result_is_blank_without_any_valid_result():
    t = pd.DataFrame(
        {"result_1": [INVALID], "result_2_if_repeat": [None], "lab_culture_result": [None]}
    )
    assert final_result(t).isna().all()


def test_trial_tests_one_row_per_test(tables):
    out = trial_tests(tables)
    assert out["test_id"].tolist() == ["T1", "T2", "T3", "T4"]
    row = out.set_index("test_id").loc["T2"]
    assert row["community"] == "Alpha"
    assert row["region"] == "NT Region A"
    assert row["test_type"] == "Point-of-care"
    assert row["result"] == "Positive"
    assert row["days_to_treatment"] == 0
    assert row["treated"] == "Yes"
    assert row["collected_to_protocol"] == "No"
    assert row["first_run_failed"] == "Yes"
    assert row["lat"] == -12.0
    assert out.set_index("test_id").loc["T1", "test_type"] == "Lab culture"


def test_trial_tests_marks_poct_live_by_visit_date(tables):
    out = trial_tests(tables).set_index("test_id")
    assert out.loc["T1", "poct_live"] == "No"  # before C1 started
    assert out.loc["T2", "poct_live"] == "Yes"  # after C1 started
    assert out.loc["T3", "poct_live"] == "No"  # C2 never started


def test_trial_tests_without_optional_tables(tables):
    del tables["gas_treatment"], tables["regions"]
    out = trial_tests(tables)
    assert len(out) == 4
    assert "days_to_treatment" not in out.columns


def _monthly_tests() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "visit_date": pd.to_datetime(
                ["2025-01-05", "2025-01-09", "2025-01-20", "2025-02-02", "2025-02-03"]
            ),
            "test_type": [
                "Point-of-care",
                "Point-of-care",
                "Lab culture",
                "Lab culture",
                "Lab culture",
            ],
            "result": ["Positive", "Negative", None, "Positive", "Positive"],
            "result_turnaround_hours": [0.5, 0.7, 80.0, 90.0, 70.0],
            "treated": ["Yes", "No", "No", "Yes", "No"],
            "days_to_treatment": [0, None, None, 4, None],
        }
    )


def test_monthly_summary_counts_and_rates():
    out = monthly_summary(_monthly_tests()).set_index("month")
    jan, feb = out.loc[pd.Timestamp("2025-01-01")], out.loc[pd.Timestamp("2025-02-01")]
    assert (jan["tests"], jan["valid"], jan["positives"]) == (3, 2, 1)
    assert jan["positivity"] == pytest.approx(0.5)
    assert jan["treated_share"] == pytest.approx(1.0)  # of positives
    assert jan["same_day_share"] == pytest.approx(1.0)
    assert feb["positives"] == 2
    assert feb["treated_share"] == pytest.approx(0.5)
    assert feb["median_days_to_treatment"] == 4


def test_monthly_summary_by_test_type():
    out = monthly_summary(_monthly_tests(), by="test_type")
    assert set(out["test_type"]) == {"Point-of-care", "Lab culture"}
    poc_jan = out[(out["test_type"] == "Point-of-care")].iloc[0]
    assert poc_jan["median_turnaround_hours"] == pytest.approx(0.6)


def test_readout_is_plain_and_honest():
    text = readout(monthly_summary(_monthly_tests()), place="All communities", min_n=1)
    assert "3 tests, 1 positive" in text
    assert "treated the same day" in text
    assert "Synthetic data" in text


def test_readout_warns_on_small_numbers():
    text = readout(monthly_summary(_monthly_tests()), place="Alpha", min_n=20)
    assert "too few" in text.lower()


def test_count_duplicate_hl7(tmp_path):
    msg = (
        "MSH|^~\\&|cobas Liat|Roche|Host|HP|20230702033517+0000||ORU^R30^ORU_R30|{}|P|2.5\n"
        "PID|||S1\n"
    )
    path = tmp_path / "gas_poct_hl7_messages.txt"
    path.write_text("# header\n\n" + "\n".join([msg.format("a"), msg.format("b"), msg.format("a")]))
    assert count_duplicate_hl7(path) == (3, 1)


def test_data_checks_lists_each_problem(tables):
    checks = data_checks(tables, trial_tests(tables), hl7=(10, 2))
    by = {c["check"]: c for c in checks}
    assert by["Analyser messages sent twice"]["count"] == 2
    assert by["Point-of-care runs with no result first time"]["count"] == 2
    assert by["Swabs not collected to protocol"]["count"] == 1
    assert by["Tests with no usable result"]["count"] == 0
    assert all({"check", "count", "why", "handled"} <= set(c) for c in checks)


def test_monthly_summary_marks_part_month():
    out = monthly_summary(_monthly_tests()).set_index("month")
    assert bool(out.loc[pd.Timestamp("2025-01-01"), "complete"])
    assert not bool(out.loc[pd.Timestamp("2025-02-01"), "complete"])  # data ends 3 Feb


def test_readout_uses_last_complete_month():
    text = readout(monthly_summary(_monthly_tests()), place="All communities", min_n=1)
    assert text.startswith("**All communities, January 2025:**")
    assert "February 2025 is not finished" in text
