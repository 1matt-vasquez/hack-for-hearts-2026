import numpy as np
import pandas as pd
import pytest

from app.core.data import (
    DataLoadError,
    infer_roles,
    load_csv,
    parse_dates,
    positive_label_guess,
    profile,
    to_binary,
)


def test_load_csv_odd_formats():
    bom = "﻿a,b\n1,x\n2,y\n".encode()
    semi = b"a;b;c\n1;2;3\n4;5;6\n"
    latin = "name,town\nJos\xe9,Broome\nAnn,Derby\n".encode("latin-1")
    tab = b"a\tb\n1\t2\n"
    assert load_csv(bom).shape == (2, 2)
    assert list(load_csv(bom).columns) == ["a", "b"]
    assert load_csv(semi).shape == (2, 3)
    assert load_csv(latin)["name"].iloc[0] == "José"
    assert load_csv(tab).shape == (1, 2)
    with pytest.raises(DataLoadError):
        load_csv(b"\x00\x01\x02\xff\xfe")
    with pytest.raises(DataLoadError):
        load_csv(b"")


def test_to_binary_variants():
    s = pd.Series(
        [
            "Positive",
            "Negative",
            "POS",
            "neg",
            "Y",
            "N",
            "yes",
            "No",
            "1",
            "0",
            "True",
            "false",
            "Detected",
            "Not detected",
            "",
            "pending",
            None,
        ]
    )
    expected = [
        True,
        False,
        True,
        False,
        True,
        False,
        True,
        False,
        True,
        False,
        True,
        False,
        True,
        False,
        pd.NA,
        pd.NA,
        pd.NA,
    ]
    out = to_binary(s)
    assert str(out.dtype) == "boolean"
    assert out.tolist() == expected
    assert to_binary(pd.Series([1, 0, 1])).tolist() == [True, False, True]


def test_to_binary_custom_positive():
    s = pd.Series(["High", "Low", "High", None])
    assert to_binary(s, positive="High").tolist() == [True, False, True, pd.NA]


def test_positive_label_guess():
    assert positive_label_guess(pd.Series(["Negative", "Positive"])) == "Positive"
    assert positive_label_guess(pd.Series(["No", "Yes", "No"])) == "Yes"
    assert positive_label_guess(pd.Series([0, 1, 1])) == "1"
    assert positive_label_guess(pd.Series(["red", "blue", "green"])) is None


def test_infer_roles_basic(trial_tables):
    tests = infer_roles(trial_tables["gas_tests"])
    assert tests["test_id"] == "id"
    assert tests["sample_collection_date"] == "date"
    assert tests["lab_culture_result"] == "binary"
    assert tests["result_1"] == "category"
    assert tests["result_turnaround_hours"] == "numeric"
    places = infer_roles(trial_tables["communities"])
    assert places["lat"] == "latitude"
    assert places["lon"] == "longitude"
    assert places["region_id"] == "category"


def test_infer_roles_id_and_text():
    rng = np.random.default_rng(0)
    words = ["sore", "healing", "red", "swollen", "family", "school", "clinic", "review"]
    notes = [" ".join(rng.choice(words, 12)) + f" note {i}" for i in range(500)]
    df = pd.DataFrame(
        {"notes": notes, "empty": [np.nan] * 500, "row": range(500), "grp": ["a", "b"] * 250}
    )
    roles = infer_roles(df)
    assert roles["notes"] == "text"
    assert roles["empty"] == "empty"
    assert roles["grp"] == "binary" or roles["grp"] == "category"


def test_profile_empty_df():
    p = profile(pd.DataFrame({"a": pd.Series(dtype=float)}))
    assert p["rows"] == 0
    assert p["cols"] == 1


def test_profile_trial_tests(trial_tables):
    p = profile(trial_tables["gas_tests"])
    assert p["rows"] == 11509
    assert set(p["missing"].columns) == {"column", "missing", "pct"}
    lab = p["missing"].set_index("column").loc["lab_culture_result"]
    assert lab["missing"] > 0


def test_parse_dates_mixed():
    s = pd.Series(["2026-01-05", "not a date", None, "2026-02-10"])
    out = parse_dates(s)
    assert out.notna().tolist() == [True, False, False, True]


def test_parse_dates_iso_and_australian():
    out = parse_dates(pd.Series(["2026-01-05", "05/01/2026", "5 Jan 2026"]))
    assert [d.strftime("%Y-%m-%d") for d in out] == ["2026-01-05"] * 3


def test_trial_folder_has_every_table(trial_tables):
    assert len(trial_tables) == 19  # all but the big dose table (see SKIP_TABLES)
    assert "prophylaxis_doses" not in trial_tables
    assert {"gas_tests", "gas_visits", "communities", "arf_episodes"} <= set(trial_tables)


# --- review fixes ---


def test_to_binary_positive_matches_float_encoded_integers():
    s = pd.Series([1.0, 0.0, np.nan, 1.0])
    assert to_binary(s, positive="1").tolist() == [True, False, pd.NA, True]


def test_to_binary_positive_leaves_unknowns_na_in_yes_no_columns():
    s = pd.Series(["Positive"] * 10 + ["Negative"] * 9 + ["Pending"])
    out = to_binary(s, positive="Positive")
    assert out.iloc[-1] is pd.NA
    assert out.iloc[:10].all() and not out.iloc[10:19].any()


def test_to_binary_positive_is_one_vs_rest_for_categories():
    s = pd.Series(["Mild", "Severe", "Moderate", "Severe"])
    assert to_binary(s, positive="Severe").tolist() == [False, True, False, True]


def test_load_csv_dedupes_headers_that_differ_by_spaces():
    df = load_csv(b"site,result,result ,age\nA,Positive,Negative,3\n")
    assert df.columns.is_unique
    assert list(df.columns)[:2] == ["site", "result"]


def test_infer_roles_flags_hospital_identifiers():
    n = 60
    df = pd.DataFrame(
        {
            "urn": range(1000, 1000 + n),
            "mrn": range(5000, 5000 + n),
            "encounter_no": range(n),
            "patient_id": [f"P{i % 6}" for i in range(n)],  # repeats across visits
            "paid": [1, 0] * (n // 2),  # ends in "id" but isn't one
            "age": np.arange(n) % 40,
        }
    )
    roles = infer_roles(df)
    assert {roles[c] for c in ["urn", "mrn", "encounter_no", "patient_id"]} == {"id"}
    assert roles["paid"] == "binary"


# --- the organisers' data: a folder of linked CSVs ---


def test_load_folder_tables_reads_nested_csvs(tmp_path):
    from app.core.data import load_folder_tables

    (tmp_path / "gas").mkdir()
    (tmp_path / "gas" / "gas_visits.csv").write_text("visit_id,community_id\nV1,C1\nV2,C2\n")
    (tmp_path / "communities.csv").write_text("community_id,region\nC1,North\nC2,South\n")
    (tmp_path / "notes.txt").write_text("not a table")
    tables = load_folder_tables(tmp_path)
    assert set(tables) == {"gas_visits", "communities"}
    assert list(tables["gas_visits"].columns) == ["visit_id", "community_id"]


def test_load_folder_tables_keeps_same_named_files_apart(tmp_path):
    from app.core.data import load_folder_tables

    for sub in ("a", "b"):
        (tmp_path / sub).mkdir()
        (tmp_path / sub / "results.csv").write_text("x\n1\n")
    assert set(load_folder_tables(tmp_path)) == {"a/results", "b/results"}


def test_load_folder_tables_missing_folder_is_empty(tmp_path):
    from app.core.data import load_folder_tables

    assert load_folder_tables(tmp_path / "nope") == {}
