"""Offline mode: record a test on the clinic laptop, keep it in a local outbox, and sync it to
the shared store when there is a connection. No Streamlit imports.

Every record gets its own ID, so a sync that is repeated (a dropped connection, a double tap)
never counts a test twice. Records hold no names or identifiers: community, date, test and
result only. In real use the shared store would be the community-controlled health service's
own server; in this demo it is a folder on the same laptop.
"""

from __future__ import annotations

import json
import os
import socket
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from app.core.trial import TEST_TYPES, VALID

RESULTS = (
    "Strep A detected",
    "Strep A not detected",
    "Strep A Indeterminate. Repeat Assay.",
    "Assay Invalid. Repeat Assay.",
    "Error Assay Aborted.",
)
TREATMENTS = ("Same day", "Later", "Not treated")
OUTBOX_FILE = "pending.jsonl"
SHARED_FILE = "records.jsonl"


def new_record(
    community_id: str,
    visit_date: str,
    test_type: str,
    result: str,
    treatment: str,
    collected_according_to_protocol: str,
) -> dict:
    """A checked, de-identified test record with its own ID."""
    if test_type not in TEST_TYPES:
        raise ValueError(f"Unknown test type: {test_type}")
    if result not in RESULTS:
        raise ValueError(f"Unknown result: {result}")
    if treatment not in TREATMENTS:
        raise ValueError(f"Unknown treatment: {treatment}")
    if collected_according_to_protocol not in ("Yes", "No"):
        raise ValueError("Collected to protocol must be Yes or No")
    return {
        "record_id": uuid.uuid4().hex,
        "recorded_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "community_id": str(community_id),
        "visit_date": str(pd.Timestamp(visit_date).date()),
        "test_type": test_type,
        "result": result,
        "treatment": treatment,
        "collected_according_to_protocol": collected_according_to_protocol,
    }


def _read(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _append(path: Path, records: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r) + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def add_record(outbox: Path, record: dict) -> str:
    """Save straight to the laptop's outbox. Works with no connection."""
    _append(Path(outbox) / OUTBOX_FILE, [record])
    return record["record_id"]


def pending(outbox: Path) -> list[dict]:
    return _read(Path(outbox) / OUTBOX_FILE)


def synced(shared: Path) -> list[dict]:
    return _read(Path(shared) / SHARED_FILE)


def sync(outbox: Path, shared: Path) -> dict[str, int]:
    """Send waiting records to the shared store, skipping any already there, then clear the
    outbox. Safe to repeat: if it stops half way, the next sync skips what already arrived."""
    waiting = pending(outbox)
    have = {r["record_id"] for r in synced(shared)}
    new = [r for r in waiting if r["record_id"] not in have]
    if new:
        _append(Path(shared) / SHARED_FILE, new)
    (Path(outbox) / OUTBOX_FILE).unlink(missing_ok=True)
    return {"sent": len(new), "already_there": len(waiting) - len(new), "waiting": 0}


def is_online(host: str = "github.com", port: int = 443, timeout: float = 1.5) -> bool:
    """Can this laptop reach the internet right now?"""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def as_trial_rows(
    records: pd.DataFrame, communities: pd.DataFrame, regions: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Synced records in the same shape as the dashboard's one-row-per-test table."""
    r = records.copy()
    out = pd.DataFrame(
        {
            "test_id": r["record_id"],
            "visit_id": r["record_id"],
            "community_id": r["community_id"],
            "visit_date": pd.to_datetime(r["visit_date"]),
            "test_type": r["test_type"].map(TEST_TYPES),
            "result": r["result"].map(VALID).astype("string"),
            "collected_to_protocol": r["collected_according_to_protocol"],
            "first_run_failed": ((r["test_type"] == "PoCT") & ~r["result"].isin(list(VALID)))
            .map({True: "Yes", False: "No"})
            .astype("string"),
            "treated": r["treatment"].map({"Same day": "Yes", "Later": "Yes", "Not treated": "No"}),
            "days_to_treatment": r["treatment"].map({"Same day": 0.0}),
            "source": "Recorded in clinic",
        }
    )
    cols = [
        c for c in ("community_id", "community_name", "region_id", "lat", "lon") if c in communities
    ]
    out = out.merge(communities[cols], on="community_id", how="left")
    out["community"] = out.get("community_name", out["community_id"])
    if regions is not None and "region_id" in out:
        out = out.merge(regions[["region_id", "health_region"]], on="region_id", how="left").rename(
            columns={"health_region": "region"}
        )
    start = pd.to_datetime(
        out["community_id"].map(communities.set_index("community_id")["poct_start_date"]),
        errors="coerce",
    )
    out["poct_start"] = start
    out["poct_live"] = (start.notna() & (out["visit_date"] >= start)).map(
        {True: "Yes", False: "No"}
    )
    return out.drop(columns=["community_name"], errors="ignore")
