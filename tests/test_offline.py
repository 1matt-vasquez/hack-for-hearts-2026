"""Offline mode: record tests on the clinic laptop, sync later, never double count."""

import pandas as pd
import pytest

from app.core.offline import add_record, as_trial_rows, new_record, pending, sync, synced


@pytest.fixture
def dirs(tmp_path):
    return tmp_path / "outbox", tmp_path / "shared"


def _rec(**kw) -> dict:
    base = {
        "community_id": "C1",
        "visit_date": "2026-01-05",
        "test_type": "PoCT",
        "result": "Strep A detected",
        "treatment": "Same day",
        "collected_according_to_protocol": "Yes",
    }
    return new_record(**(base | kw))


def test_records_wait_in_the_outbox(dirs):
    outbox, _ = dirs
    add_record(outbox, _rec())
    add_record(outbox, _rec(result="Strep A not detected"))
    assert len(pending(outbox)) == 2


def test_new_record_has_an_id_and_no_identifiers():
    r = _rec()
    assert len(r["record_id"]) >= 32
    assert "recorded_at" in r
    assert not {"name", "patient_name", "dob", "date_of_birth"} & set(r)


def test_new_record_rejects_unknown_values():
    with pytest.raises(ValueError):
        _rec(result="maybe")
    with pytest.raises(ValueError):
        _rec(test_type="guess")


def test_sync_moves_records_and_empties_the_outbox(dirs):
    outbox, shared = dirs
    add_record(outbox, _rec())
    out = sync(outbox, shared)
    assert out == {"sent": 1, "already_there": 0, "waiting": 0}
    assert pending(outbox) == []
    assert len(synced(shared)) == 1


def test_sync_twice_never_double_counts(dirs):
    outbox, shared = dirs
    r = _rec()
    add_record(outbox, r)
    sync(outbox, shared)
    add_record(outbox, r)  # the same record sent again, e.g. after a dropped connection
    out = sync(outbox, shared)
    assert out["sent"] == 0 and out["already_there"] == 1
    assert len(synced(shared)) == 1


def test_as_trial_rows_matches_the_dashboard_table():
    recs = pd.DataFrame(
        [_rec(), _rec(result="Assay Invalid. Repeat Assay.", treatment="Not treated")]
    )
    communities = pd.DataFrame(
        {
            "community_id": ["C1"],
            "community_name": ["Alpha"],
            "region_id": ["R01"],
            "lat": [-12.0],
            "lon": [130.0],
            "poct_start_date": ["2025-01-01"],
        }
    )
    regions = pd.DataFrame({"region_id": ["R01"], "health_region": ["NT Region A"]})
    rows = as_trial_rows(recs, communities, regions)
    first = rows.iloc[0]
    assert first["community"] == "Alpha" and first["region"] == "NT Region A"
    assert first["result"] == "Positive" and first["test_type"] == "Point-of-care"
    assert first["days_to_treatment"] == 0 and first["treated"] == "Yes"
    assert first["poct_live"] == "Yes"
    assert pd.isna(rows.iloc[1]["result"]) and rows.iloc[1]["first_run_failed"] == "Yes"
    assert isinstance(first["visit_date"], pd.Timestamp)
