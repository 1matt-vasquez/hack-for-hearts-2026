"""The clinic follow-up list: positive Strep A tests with no treatment recorded. No Streamlit code here."""

import json
import os
from pathlib import Path

import pandas as pd

import data

# The dataset ends in December 2025, so the app acts as if today were this day.
TODAY = pd.Timestamp("2025-11-21")
RECENT_DAYS = 28
STORE = Path(__file__).parent / "records" / "followups.json"

TREATMENTS = ["Bicillin (BPG) injection", "Oral trimethoprim sulfamethoxazole antibiotics", "Other oral antibiotic", "Other treatment"]
# Outcome -> the status it gives the person on the list. Only a recorded treatment closes a case.
STATUS = {
    "Treatment given": "Closed",
    "Could not contact": "Contact again",
    "Referred to doctor": "Check the referral",
    "Family declined": "Needs a clinician",
    "Moved to another community": "Needs a handover",
}
NEEDS_DATE = ["Could not contact", "Referred to doctor"]
REASON = {"GAS impetigo": "Skin sore", "GAS Pharyngitis": "Sore throat"}


def build_worklist(journey):
    """Return (open cases, lab tests still waiting) for every clinic, using only what was known on TODAY."""
    known = journey[journey["visit_date"] <= TODAY].copy()
    known["result_date"] = (known["visit_date"] + pd.to_timedelta(known["result_turnaround_hours"], unit="h")).dt.normalize()
    treated_on = known["visit_date"] + pd.to_timedelta(known["days_to_treatment"], unit="D")
    waiting = known[known["result_date"] > TODAY]
    cases = known[known["positive"] & (known["result_date"] <= TODAY) & ~(treated_on <= TODAY)].copy()
    cases["days_waiting"] = (TODAY - cases["result_date"]).dt.days
    cases["reason"] = cases["diagnosis"].replace(REASON)
    cases["test"] = cases["test_type"].replace({"PoCT": "Point-of-care", "Laboratory culture": "Laboratory"})

    people = data.read_table("gas_participants")[["participant_id", "date_of_birth", "community_of_residence", "community_currently_staying_in", "patient_id"]]
    cases = cases.merge(people, on="participant_id", how="left")
    cases["age"] = (TODAY - pd.to_datetime(cases.pop("date_of_birth"))).dt.days // 365.25
    cases["age"] = cases["age"].astype(int)
    cases = cases.merge(_injections(cases["patient_id"].dropna()), on="patient_id", how="left")
    return cases.sort_values(["days_waiting", "visit_id"], ascending=[False, True]), waiting


def _injections(patient_ids):
    """The most recent penicillin injection due on or before TODAY for people on the RHD register."""
    doses = data.read_table("prophylaxis_doses")
    doses = doses[doses["patient_id"].isin(set(patient_ids))].copy()
    doses["scheduled_date"] = pd.to_datetime(doses["scheduled_date"])
    doses = doses[(doses["scheduled_date"] <= TODAY) & (doses["scheduled_date"] > TODAY - pd.Timedelta(days=60))]
    # A late dose given after TODAY was not known yet.
    given = pd.to_datetime(doses["given_date"]) <= TODAY
    doses["injection_given"] = given
    last = doses.sort_values("scheduled_date").groupby("patient_id").tail(1)
    return last[["patient_id", "scheduled_date", "injection_given"]].rename(columns={"scheduled_date": "injection_due"})


# ---------- saved records ----------


def load_records():
    """visit_id -> list of records, oldest first. A damaged file must not stop the clinic list."""
    try:
        saved = json.loads(STORE.read_text(encoding="utf-8"))
        return {k: v for k, v in saved.items() if isinstance(v, list) and v and all(r.get("outcome") in STATUS for r in v)}
    except (OSError, ValueError, AttributeError):
        return {}


def _write(records):
    STORE.parent.mkdir(exist_ok=True)
    draft = STORE.with_suffix(".tmp")
    draft.write_text(json.dumps(records, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(draft, STORE)  # swap in one step, so a crash cannot leave half a file


def add_record(visit_id, record):
    records = load_records()
    records.setdefault(visit_id, []).append(record)
    _write(records)


def undo_record(visit_id):
    records = load_records()
    if records.get(visit_id):
        records[visit_id].pop()
        if not records[visit_id]:
            del records[visit_id]
        _write(records)


def clear_records():
    _write({})


def check_record(outcome, treatment, next_date):
    """Return a plain message if the record is not complete, or None."""
    if outcome not in STATUS:
        return "Choose what happened."
    if outcome == "Treatment given" and treatment not in TREATMENTS:
        return "Choose the treatment that was given."
    if outcome in NEEDS_DATE and next_date is None:
        return "Choose the date to contact or check again."
    if next_date is not None and pd.Timestamp(next_date) < TODAY:
        return "The next date must be today or later."
    return None
