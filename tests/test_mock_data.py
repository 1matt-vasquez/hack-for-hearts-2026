import re

import pandas as pd

from scripts.make_mock_data import make_patient_register, make_strep_a_tests

STREP_COLUMNS = [
    "test_id",
    "test_date",
    "community",
    "remoteness",
    "latitude",
    "longitude",
    "age",
    "sex",
    "sore_site",
    "sore_count",
    "poc_result",
    "lab_result",
    "days_to_lab_result",
    "treated_same_day",
    "household_size",
    "prior_skin_sores_12m",
]

REGISTER_COLUMNS = [
    "patient_id",
    "age",
    "sex",
    "region",
    "household_size",
    "prior_arf_episodes",
    "sore_throat_presentations_12m",
    "skin_sore_presentations_12m",
    "bpg_doses_due",
    "bpg_doses_received",
    "adherence_pct",
    "distance_to_clinic_km",
    "missed_appointments",
    "echo_result",
    "rhd_severity",
    "high_risk",
]


def test_strep_columns():
    df = make_strep_a_tests()
    assert list(df.columns) == STREP_COLUMNS
    assert len(df) == 2000


def test_strep_signal():
    df = make_strep_a_tests()
    known = df[df["lab_result"].isin(["Positive", "Negative"])]
    lab_pos = known["lab_result"] == "Positive"
    poc_pos = known["poc_result"] == "Positive"
    sensitivity = (poc_pos & lab_pos).sum() / lab_pos.sum()
    specificity = (~poc_pos & ~lab_pos).sum() / (~lab_pos).sum()
    assert 0.85 <= sensitivity <= 0.95
    assert 0.92 <= specificity <= 0.98

    overall = lab_pos.mean()
    by_comm = lab_pos.groupby(known["community"]).mean().sort_values(ascending=False)
    assert set(by_comm.index[:2]) == {"Community 03", "Community 08"}
    assert by_comm.iloc[1] >= 1.5 * overall


def test_strep_has_pending_lab_results():
    df = make_strep_a_tests()
    pending = df["lab_result"].isna().mean()
    assert 0.01 <= pending <= 0.06


def test_register_columns():
    df = make_patient_register()
    assert list(df.columns) == REGISTER_COLUMNS
    assert set(df["high_risk"].unique()) == {0, 1}
    assert 0.1 <= df["high_risk"].mean() <= 0.4


def test_no_real_places():
    df = make_strep_a_tests()
    assert all(re.fullmatch(r"Community \d{2}", c) for c in df["community"].unique())


def test_deterministic():
    pd.testing.assert_frame_equal(make_strep_a_tests(), make_strep_a_tests())
