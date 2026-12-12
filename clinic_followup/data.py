"""Load, summarise and clean the Hack for Hearts synthetic data. No Streamlit code here."""

import csv
import io
import re
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parent.parent / "data" / "trial" / "data"
POSITIVE, NEGATIVE = "Strep A detected", "Strep A not detected"
NO_RESULT = "Invalid|Aborted|Indeterminate"
BLANK_WORDS = {"", "na", "n/a", "nan", "null", "none", "-", "--", "?"}
AGE_LABELS = ["0-4", "5-14", "15-24", "25-34", "35-44", "45+"]
AGE_EDGES = [-1, 4, 14, 24, 34, 44, 130]


def read_table(name):
    return pd.read_csv(DATA / f"{name}.csv", low_memory=False)


def age_band(age):
    return pd.cut(age, AGE_EDGES, labels=AGE_LABELS)


def build_journey():
    """One row per Strep A test: visit -> result -> treatment -> follow-up."""
    tests = read_table("gas_tests")
    final = tests["result_2_if_repeat"].fillna(tests["result_1"])
    # README rule: if the analyser never gave a valid result, use the lab culture.
    failed = final.str.contains(NO_RESULT, na=True)
    tests["final_result"] = final.where(~failed, tests["lab_culture_result"])
    people = read_table("gas_participants")[["participant_id", "sex", "date_of_birth"]]
    journey = (
        tests[["visit_id", "test_type", "final_result", "result_turnaround_hours"]]
        .merge(read_table("gas_visits")[["visit_id", "participant_id", "community_id", "visit_date", "diagnosis", "recruitment_source", "skin_sores_present"]], on="visit_id")
        .merge(people, on="participant_id", how="left")
        .merge(read_table("gas_treatment")[["visit_id", "treatment_administered", "days_to_treatment", "referred_for_follow_up"]], on="visit_id", how="left")
        .merge(read_table("gas_outcomes")[["visit_id", "follow_up_completed"]], on="visit_id", how="left")
    )
    journey["visit_date"] = pd.to_datetime(journey["visit_date"])
    age = (journey["visit_date"] - pd.to_datetime(journey["date_of_birth"])).dt.days // 365.25
    journey["age_band"] = age_band(age).astype(str)
    journey["year"] = journey["visit_date"].dt.year
    journey["month"] = journey["visit_date"].dt.month
    journey["positive"] = journey["final_result"].eq(POSITIVE)
    journey["treatment_recorded"] = np.where(journey["treatment_administered"].notna(), "Yes", "No")
    return journey.drop(columns="date_of_birth")


def build_episodes():
    """Rheumatic fever episodes with the person's home community."""
    episodes = read_table("arf_episodes").merge(read_table("patients")[["patient_id", "community_id"]], on="patient_id", how="left")
    episodes["onset_date"] = pd.to_datetime(episodes["onset_date"])
    episodes["year"] = episodes["onset_date"].dt.year
    episodes["month"] = episodes["onset_date"].dt.month
    episodes["age_band"] = age_band(episodes["age_at_onset"]).astype(str)
    return episodes


def headline_numbers(journey):
    positives = journey[journey["positive"]]
    wait = journey.groupby("test_type")["result_turnaround_hours"].median()
    doses = read_table("adherence_summary")
    return {
        "tests": len(journey),
        "positives": len(positives),
        "untreated": int((positives["treatment_recorded"] == "No").sum()),
        "followed": int((positives["follow_up_completed"] == "Yes").sum()),
        "lab_hours": wait["Laboratory culture"],
        "poct_minutes": wait["PoCT"] * 60,
        "no_prior_arf": (read_table("rhd_diagnoses")["previous_arf"] == "No").mean(),
        "doses_missed": 1 - doses["doses_given"].sum() / doses["doses_scheduled"].sum(),
    }


def treated_by_day(journey):
    """Share of positive tests with a treatment recorded by day 0..7, for each test type."""
    rows = []
    for test_type, group in journey[journey["positive"]].groupby("test_type"):
        for day in range(8):
            rows.append({"Test": "Point-of-care" if test_type == "PoCT" else "Laboratory", "Day": day, "Share": (group["days_to_treatment"] <= day).mean()})
    return pd.DataFrame(rows)


# ---------- reading uploads ----------


def read_hl7(text):
    """Turn raw analyser messages into one row per message."""
    rows = []
    for block in re.split(r"\r?\n\s*\r?\n", text):
        segments = [line.strip().split("|") for line in block.splitlines() if line.strip() and not line.startswith("#")]
        if not segments or segments[0][0] != "MSH":
            continue
        field = lambda seg, i: seg[i] if len(seg) > i else ""
        found = {s[0]: s for s in reversed(segments)}
        row = {"message_id": field(found["MSH"], 9), "sent_utc": field(found["MSH"], 6), "sample_id": field(found.get("PID", []), 3), "result": "", "ct_value": ""}
        for obx in (s for s in segments if s[0] == "OBX"):
            if field(obx, 2) == "ST":
                row["result"] = field(obx, 5)
            elif "99_ROC" in field(obx, 3):
                row["ct_value"] = field(obx, 5).strip('"')
        rows.append(row)
    if not rows:
        raise ValueError("No analyser messages found in this file.")
    return pd.DataFrame(rows)


def read_upload(raw):
    """Read an uploaded CSV or HL7 file. Raise ValueError with a plain message if it cannot be read."""
    if not raw.strip():
        raise ValueError("This file is empty.")
    if b"\x00" in raw[:4000] or raw[:2] == b"PK":
        raise ValueError("This is not a text file. Save it as CSV, then try again.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252", errors="replace")
    if re.search(r"^MSH\|", text, re.M):
        return read_hl7(text)
    try:
        delimiter = csv.Sniffer().sniff(text[:5000], ",;\t|").delimiter
    except csv.Error:
        delimiter = ","
    # Keep rows that are too long, drop the extra cells, and count them so the app can tell the user.
    try:
        rows = [row for row in csv.reader(io.StringIO(text), delimiter=delimiter) if row]
    except csv.Error:
        raise ValueError("This file does not look like a table. Check that it is a CSV.") from None
    width = len(rows[0]) if rows else 0
    table = pd.DataFrame([(row + [""] * width)[:width] for row in rows[1:]], columns=rows[0] if rows else None, dtype=str)
    if table.empty or len(table.columns) < 2:
        raise ValueError("This file needs a header row, two or more columns, and at least one row of data.")
    table.attrs["long_rows"] = sum(len(row) > width for row in rows)
    return table


# ---------- cleaning ----------


def _date_columns(table):
    return [c for c in table.columns if re.search(r"(^|_)date($|_)", str(c).lower()) and "utc" not in str(c).lower()]


def _parse_date(value):
    """Read common date styles. Day comes first, as in Australia."""
    for style in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d %b %Y", "%d %B %Y", "%Y/%m/%d"):
        try:
            return pd.Timestamp(pd.to_datetime(value, format=style))
        except (ValueError, TypeError):
            continue
    return pd.NaT


def allowed_values():
    """Column name -> accepted spellings, from the data dictionary."""
    words = {}
    for row in read_table("data_dictionary").dropna(subset=["allowed_values"]).itertuples():
        words.setdefault(row.column, {}).update({v.lower(): v for v in row.allowed_values.split(" | ")})
    return words


def clean_table(table, trim=True, blanks=True, spelling=True, dates=True, repeats=True):
    """Apply the chosen fixes. Return (clean table, list of changes, rows a person should check)."""
    out = table.copy()
    out.columns = [str(c).strip() for c in out.columns]
    # Two columns with one name would break every later step.
    out = out.loc[:, ~out.columns.duplicated()].fillna("").astype(str)
    changes = []

    def apply(label, make_new):
        nonlocal out
        new = make_new(out)
        changes.append((label, int((new != out).to_numpy().sum())))
        out = new

    if trim:
        apply("Extra spaces removed", lambda t: t.apply(lambda s: s.str.replace(r"\s+", " ", regex=True).str.strip()))
    if blanks:
        apply("Placeholder words set to blank", lambda t: t.where(~t.apply(lambda s: s.str.strip().str.lower().isin(BLANK_WORDS)), ""))
    if spelling:
        known = allowed_values()
        yes_no = {"y": "Yes", "yes": "Yes", "n": "No", "no": "No"}

        def fix(series):
            accepted = known.get(series.name, {})
            if "yes" in accepted:
                accepted = {**yes_no, **accepted}
            return series.map(lambda v: accepted.get(v.lower(), v)) if accepted else series

        apply("Spellings matched to the data dictionary", lambda t: t.apply(fix))
    date_cols = _date_columns(out)
    parsed = {c: out[c].map({v: _parse_date(v) for v in out[c].unique()}) for c in date_cols}
    if dates:
        apply("Dates rewritten as year-month-day", lambda t: t.assign(**{c: parsed[c].dt.strftime("%Y-%m-%d").where(parsed[c].notna(), t[c]) for c in date_cols}))
    if repeats:
        before = len(out)
        out = out.drop_duplicates()
        changes.append(("Repeated rows removed", before - len(out)))

    # Problems a computer should not guess at. Flag them and leave the value alone.
    notes = pd.Series("", index=out.index)

    def flag(mask, message):
        mask = mask.reindex(out.index, fill_value=False)
        notes.loc[mask] += message + ". "

    for c in date_cols:
        flag((out[c] != "") & parsed[c].isna(), f"Cannot read {c}")
        if "expiry" not in c:
            flag(parsed[c] > pd.Timestamp.today(), f"{c} is in the future")
    first = out.columns[0]
    if first.endswith("_id"):
        flag(out[first] == "", f"{first} is missing")
        flag((out[first] != "") & out[first].duplicated(keep=False), f"{first} is used more than once")
    for c in out.columns:
        if re.search(r"age|number_of|hours|days|count|population", c.lower()):
            numbers = pd.to_numeric(out[c], errors="coerce")
            flag(numbers < 0, f"{c} is below zero")
    check = out[notes != ""].copy()
    check.insert(0, "what_to_check", notes[notes != ""].str.strip())
    return out, changes, check


def messy_example():
    """A small sample with mistakes added on purpose, so the cleaner has something to show."""
    t = read_table("gas_visits")[["visit_id", "participant_id", "visit_date", "diagnosis", "skin_sores_present", "number_of_lesions"]].head(60).astype(object)
    t["number_of_lesions"] = t["number_of_lesions"].map(lambda v: "" if pd.isna(v) else str(int(v)))
    for i in range(0, 60, 5):
        t.loc[i, "visit_date"] = pd.Timestamp(t.loc[i, "visit_date"]).strftime("%d/%m/%Y")
    for i in range(1, 60, 6):
        t.loc[i, "diagnosis"] = "  " + t.loc[i, "diagnosis"].upper() + " "
    for i in range(2, 60, 7):
        t.loc[i, "skin_sores_present"] = t.loc[i, "skin_sores_present"][0].lower()
    for i in range(3, 60, 9):
        t.loc[i, "number_of_lesions"] = "N/A"
    t.loc[8, "visit_date"], t.loc[17, "visit_date"] = "31/02/2024", "2062-05-14"
    t.loc[26, "number_of_lesions"], t.loc[33, "visit_id"] = "-4", ""
    return pd.concat([t, t.iloc[[4, 11, 19, 28, 40]]], ignore_index=True)
