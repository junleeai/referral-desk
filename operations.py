"""Portable, bounded worklist queries. All SQL identifiers come from fixed maps."""

from dataclasses import dataclass
from datetime import date
import csv
import io
import sqlite3

from pipeline import AS_OF, CLINICS, FIELDS, ROOT, run

STATUSES = ("Pending", "Scheduled", "Completed", "Cancelled")
ISSUES = {
    "Missing patient ID": "patient_id IS NULL",
    "Missing code": "diagnosis_code IS NULL",
    "Missing documents": "documents_complete='no'",
    "Possible duplicate": "possible_duplicate=1",
}
ANY_ISSUE = "(" + " OR ".join(ISSUES.values()) + ")"
STATES = ("Open", "Under review", "Resolved", "Dismissed")
ACTIVE = "review_state IN ('Open','Under review')"
SORTS = {
    "Newest first": "created_date DESC",
    "Oldest first": "created_date",
    "Next contact": "CASE WHEN due_date IS NULL THEN 1 ELSE 0 END, due_date",
    "Referral ID": "referral_id",
    "Recently updated": "updated_at_utc DESC",
    "Specialty": "specialty",
    "Status": "status",
    "Patient ID": "patient_id",
}
DUE = {
    "Overdue": "due_date < ?",
    "Due today": "due_date = ?",
    "Upcoming": "due_date > ?",
    "Due or overdue": "due_date <= ?",
}
BANDS = {
    "0–6 days": "age BETWEEN 0 AND 6",
    "7–13 days": "age BETWEEN 7 AND 13",
    "14–29 days": "age BETWEEN 14 AND 29",
    "30+ days": "age >= 30",
    "After check date": "age < 0",
}


@dataclass(frozen=True)
class Filters:
    day: date = AS_OF
    clinic: str = ""
    term: str = ""
    specialty: str = ""
    status: str = ""
    start: date | None = None
    end: date | None = None
    issue: str = ""
    due: str = ""
    review: str = ""
    sort: str = "Newest first"

    def __post_init__(self):
        if type(self.day) is not date or any(
            x is not None and type(x) is not date for x in (self.start, self.end)
        ):
            raise ValueError("Choose valid calendar dates.")
        if self.start and self.end and self.start > self.end:
            raise ValueError("The end date must be on or after the start date.")
        for value, options in [
            (self.clinic, CLINICS),
            (self.status, STATUSES),
            (self.due, DUE),
            (self.issue, (*ISSUES, "Any issue", "No issues")),
            (self.review, (*STATES, "Unresolved")),
        ]:
            if value and value not in options:
                raise ValueError("Unknown filter.")
        if self.sort not in SORTS or len(self.term) > 100:
            raise ValueError("Invalid sort or search term.")


def initialize(db):
    from ehr_sync import initialize as initialize_ehr

    sqlite = isinstance(db, sqlite3.Connection)
    exists = (
        "SELECT 1 FROM sqlite_master WHERE name='ehr_review'"
        if sqlite
        else "SELECT 1 WHERE to_regclass('ehr_review') IS NOT NULL"
    )
    if not run(db, exists).fetchone():
        initialize_ehr(db)
    for statement in (ROOT / "sql/operations.sql").read_text().split(";"):
        if statement.strip():
            run(db, statement)
    db.commit()


def records(db, sql, args=()):
    cursor = run(db, sql, args)
    names = [c[0] for c in cursor.description]
    return [dict(zip(names, row)) for row in cursor]


def specialties(db, clinic=""):
    clause = " WHERE clinic_id=?" if clinic else ""
    return [
        r[0]
        for r in run(
            db,
            "SELECT DISTINCT specialty FROM referrals" + clause + " ORDER BY specialty",
            (clinic,) if clinic else (),
        )
    ]


# Apply the four-field rule to the entire source, even if the other member is filtered out.
DUPLICATE = """CASE WHEN r.patient_id IS NOT NULL AND EXISTS (
 SELECT 1 FROM referrals p WHERE p.patient_id=r.patient_id AND p.clinic_id=r.clinic_id
 AND p.specialty=r.specialty AND p.created_date=r.created_date AND p.referral_id<>r.referral_id
) THEN 1 ELSE 0 END"""


def query(db, f, ref=None, summary=False):
    sqlite = isinstance(db, sqlite3.Connection)
    age = (
        "CAST(julianday(?)-julianday(r.created_date) AS INTEGER)"
        if sqlite
        else "CAST(? AS DATE)-CAST(r.created_date AS DATE)"
    )
    due = (
        "date(r.created_date,'+7 days')"
        if sqlite
        else "to_char(CAST(r.created_date AS DATE)+7,'YYYY-MM-DD')"
    )
    args = [f.day.isoformat()]
    where = []
    for field, op, value in (
        ("clinic_id", "=", f.clinic),
        ("referral_id", "=", ref),
        ("specialty", "=", f.specialty),
        ("status", "=", f.status),
        ("created_date", ">=", f.start),
        ("created_date", "<=", f.end),
    ):
        if value:
            where.append(f"r.{field} {op} ?")
            args.append(str(value))
    if f.term.strip():
        term = f.term.strip().upper().replace("!", "!!").replace("%", "!%").replace("_", "!_")
        where.append("(UPPER(r.referral_id) LIKE ? ESCAPE '!' OR UPPER(r.patient_id) LIKE ? ESCAPE '!')")
        args.extend(["%" + term + "%"] * 2)
    extra = " AND ".join(where) if where else "1=1"
    sql = f"""WITH base AS (
      SELECT r.*, {age} AS age, {DUPLICATE} AS possible_duplicate,
        CASE WHEN r.status='Pending' THEN COALESCE(a.next_contact,{due}) END AS due_date,
        a.action_id,a.logged_utc,a.actor,a.note,m.outcome,m.assigned_to
      FROM referrals r LEFT JOIN actions a ON a.action_id=(
        SELECT action_id FROM actions WHERE referral_id=r.referral_id
        ORDER BY logged_utc DESC,action_id DESC LIMIT 1)
      LEFT JOIN contact_details m ON m.action_id=a.action_id WHERE {extra}
    )"""
    if summary:
        return sql, args
    sql += f""", reviewed AS (
      SELECT b.*, h.revision, CASE WHEN {ANY_ISSUE} THEN COALESCE(h.state,'Open') END AS review_state
      FROM base b LEFT JOIN review_history h ON h.kind='referral' AND h.item=b.referral_id
        AND h.source_stamp=b.updated_at_utc AND h.duplicate_flag=b.possible_duplicate
        AND h.revision=(SELECT MAX(x.revision) FROM review_history x WHERE x.kind='referral'
          AND x.item=b.referral_id AND x.source_stamp=b.updated_at_utc AND x.duplicate_flag=b.possible_duplicate)
    )"""
    filters = []
    if f.issue:
        filters.append(ISSUES.get(f.issue, ("NOT " if f.issue == "No issues" else "") + ANY_ISSUE))
    if f.due:
        filters.append(DUE[f.due])
        args.append(str(f.day))
    if f.review:
        if f.review == "Unresolved":
            filters.append(ACTIVE)
        else:
            filters.append("review_state=?")
            args.append(f.review)
    return sql + ", hits AS (SELECT * FROM reviewed WHERE " + (
        " AND ".join(filters) or "1=1"
    ) + ") ", args


def annotate(row, day):
    flags = []
    if not row["patient_id"]:
        flags.append("Missing patient ID")
    if not row["diagnosis_code"]:
        flags.append("Missing code")
    if row["documents_complete"] == "no":
        flags.append("Missing documents")
    if row["possible_duplicate"]:
        flags.append("Possible duplicate")
    row["issues"] = " / ".join(flags)
    due = row["due_date"]
    row["timing"] = (
        ""
        if not due
        else "Overdue"
        if due < str(day)
        else "Due today"
        if due == str(day)
        else "Upcoming"
    )
    return row


def page(db, f, number=1, size=25):
    if type(number) is not int or number < 1 or size not in (10, 25, 50, 100):
        raise ValueError("Invalid page or page size.")
    sql, args = query(db, f)
    total = run(db, sql + "SELECT COUNT(*) FROM hits", args).fetchone()[0]
    number = min(number, max(1, (total + size - 1) // size))
    rows = (
        records(
            db,
            sql + f"SELECT * FROM hits ORDER BY {SORTS[f.sort]},referral_id LIMIT ? OFFSET ?",
            [*args, size, (number - 1) * size],
        )
        if total
        else []
    )
    return total, number, [annotate(r, f.day) for r in rows]


def export_csv(db, f):
    sql, args = query(db, f)
    cursor = run(db, sql + f"SELECT * FROM hits ORDER BY {SORTS[f.sort]},referral_id", args)
    names = [c[0] for c in cursor.description]
    cols = FIELDS + [
        "age",
        "due_date",
        "timing",
        "issues",
        "review_state",
        "assigned_to",
        "actor",
        "outcome",
        "logged_utc",
        "as_of",
    ]
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(cols)
    for values in cursor:
        row = annotate(dict(zip(names, values)), f.day)
        row["as_of"] = str(f.day)
        writer.writerow(
            "'" + v if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")) else v
            for v in (row[k] for k in cols)
        )
    return output.getvalue().encode("utf-8-sig")


def overview(db, day=AS_OF, clinic=""):
    sql, args = query(db, Filters(day, clinic), summary=True)
    expressions = {s.lower(): f"status='{s}'" for s in STATUSES}
    expressions.update(
        overdue="due_date < ?",
        today="due_date = ?",
        flagged=ANY_ISSUE,
        documents=ISSUES["Missing documents"],
        duplicates=ISSUES["Possible duplicate"],
        missing_id=ISSUES["Missing patient ID"],
        missing_code=ISSUES["Missing code"],
    )
    args.extend([str(day), str(day)])
    expressions.update({f"age{i}": cond for i, cond in enumerate(BANDS.values())})
    sums = ", ".join(
        f"SUM(CASE WHEN {cond} THEN 1 ELSE 0 END) AS {k}" for k, cond in expressions.items()
    )
    grouped = records(
        db, sql + f" SELECT clinic_id,COUNT(*) AS total,{sums} FROM base GROUP BY clinic_id", args
    )
    zero = dict.fromkeys(["total", *expressions], 0)
    clinics = {c: zero.copy() for c in ([clinic] if clinic else CLINICS)}
    for row in grouped:
        clinics[row.pop("clinic_id")] = row
    return {k: sum(c[k] for c in clinics.values()) for k in zero}, clinics


def detail(db, ref, clinic="", day=AS_OF):
    if not ref:
        return None
    sql, args = query(db, Filters(day, clinic), ref)
    rows = records(db, sql + "SELECT * FROM hits", args)
    return annotate(rows[0], day) if rows else None


def history(db, ref):
    source = records(
        db,
        """SELECT updated_at_utc,snapshot FROM source_history
                            WHERE referral_id=? ORDER BY updated_at_utc DESC""",
        (ref,),
    )
    contacts = records(
        db,
        """SELECT logged_utc, actor, outcome, note, assigned_to, next_contact
            FROM actions LEFT JOIN contact_details USING(action_id)
            WHERE referral_id=? ORDER BY logged_utc DESC,action_id DESC""",
        (ref,),
    )
    return source, contacts


def related(db, row):
    return records(
        db,
        """SELECT referral_id,status,diagnosis_code FROM referrals
        WHERE patient_id=? AND clinic_id=? AND specialty=? AND created_date=? AND referral_id<>?
        ORDER BY referral_id LIMIT 25""",
        [row[k] for k in ("patient_id", "clinic_id", "specialty", "created_date", "referral_id")],
    )


def review_log(db, kind, item):
    return records(
        db,
        """SELECT logged_utc,actor,state,note,source_stamp FROM review_history
        WHERE kind=? AND item=? ORDER BY logged_utc DESC,revision DESC""",
        (kind, str(item)),
    )


REJECTS = """WITH items AS (
 SELECT e.*,COALESCE(h.state,'Open') AS review_state,h.revision FROM ehr_review e
 LEFT JOIN review_history h ON h.kind='event' AND h.item=CAST(e.position_id AS TEXT)
 AND h.revision=(SELECT MAX(x.revision) FROM review_history x WHERE x.kind='event'
 AND x.item=CAST(e.position_id AS TEXT))
) """


def rejected(db, state="", number=1, position=None):
    if state not in ("", "Unresolved", *STATES) or number < 1:
        raise ValueError("Invalid investigation filter.")
    condition, args = "1=1", []
    if position is not None:
        condition, args = "position_id=?", [position]
    elif state == "Unresolved":
        condition = ACTIVE
    elif state:
        condition, args = "review_state=?", [state]
    clause = " FROM items WHERE " + condition
    total = run(db, REJECTS + "SELECT COUNT(*)" + clause, args).fetchone()[0]
    rows = records(
        db,
        REJECTS + "SELECT *" + clause + " ORDER BY position_id DESC LIMIT 10 OFFSET ?",
        [*args, (number - 1) * 10],
    )
    return total, rows


def monitor(db):
    latest = records(db, "SELECT * FROM ehr_runs ORDER BY started_utc DESC LIMIT 25")
    last_ok = run(db, "SELECT MAX(finished_utc) FROM ehr_runs WHERE state='complete'").fetchone()[0]
    pending = run(db, REJECTS + "SELECT COUNT(*) FROM items WHERE " + ACTIVE).fetchone()[0]
    return latest, last_ok, pending
