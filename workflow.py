"""Optimistic snapshots and transactional staff activity, independent of Streamlit."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
import sqlite3
import uuid

from operations import STATES, detail, rejected
from pipeline import run

OUTCOMES = ("Reached patient", "Left message", "No response", "Requested documents", "Other")


class Conflict(Exception):
    pass


@dataclass(frozen=True)
class Snapshot:
    kind: str
    item: str
    stamp: str
    duplicate: int
    revision: int
    last_action: str | None
    clinic: str


def snapshot(row):
    if "position_id" in row:
        return Snapshot(
            "event", str(row["position_id"]), row["received_utc"], 0, row["revision"] or 0, None, ""
        )
    return Snapshot(
        "referral",
        row["referral_id"],
        row["updated_at_utc"],
        row["possible_duplicate"],
        row["revision"] or 0,
        row["action_id"],
        row["clinic_id"],
    )


def save(db, expected, actor, note, *, outcome=None, assigned="", next_date=None, day=None, state=None):
    actor, note, assigned = actor.strip(), note.strip(), assigned.strip()
    if not actor or not note or len(actor) > 60 or len(note) > 1000 or len(assigned) > 60:
        raise ValueError("Enter a staff alias and note within the displayed limits.")
    if state is None and (
        expected.kind != "referral"
        or outcome not in OUTCOMES
        or type(next_date) is not date
        or type(day) is not date
        or next_date < day
    ):
        raise ValueError("Choose an outcome and a next contact date on or after the check date.")
    if state is not None and (state not in STATES or outcome is not None):
        raise ValueError("Choose a valid review state.")
    try:
        # Use a dedicated write connection. Lock first, then compare the originally displayed version.
        if isinstance(db, sqlite3.Connection):
            run(db, "BEGIN IMMEDIATE")
        elif expected.kind == "referral":
            run(db, "SELECT referral_id FROM referrals WHERE referral_id=? FOR UPDATE", (expected.item,))
        else:
            run(
                db,
                "SELECT position_id FROM ehr_events WHERE position_id=? FOR UPDATE",
                (int(expected.item),),
            )
        if expected.kind == "referral":
            row = detail(db, expected.item, expected.clinic)
        else:
            _, rows = rejected(db, position=int(expected.item))
            row = rows[0] if rows else None
        if not row or snapshot(row) != expected:
            raise Conflict(
                "The source or staff history changed. Check the latest details before saving again."
            )
        stamp = datetime.now(timezone.utc).isoformat(timespec="microseconds")
        if state is not None:
            if not row["review_state"]:
                raise ValueError("There is no active source flag to review.")
            run(
                db,
                "INSERT INTO review_history VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    expected.kind,
                    expected.item,
                    expected.stamp,
                    expected.duplicate,
                    expected.revision + 1,
                    state,
                    actor,
                    note,
                    stamp,
                ),
            )
        else:
            if row["status"] != "Pending" or not row["patient_id"]:
                raise Conflict("Follow-up requires a pending referral with a patient ID.")
            action = uuid.uuid4().hex
            run(
                db,
                "INSERT INTO actions VALUES (?,?,?,?,?,?)",
                (action, expected.item, actor, note, str(next_date), stamp),
            )
            run(db, "INSERT INTO contact_details VALUES (?,?,?)", (action, outcome, assigned or actor))
        db.commit()
    except Exception:
        db.rollback()
        raise
