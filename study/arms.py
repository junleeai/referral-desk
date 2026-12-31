"""No outcome labels passed to any workflow."""

from contextlib import closing
from datetime import date, timedelta
from random import Random
from unittest.mock import patch
from dataclasses import dataclass, field
import ehr_sync
import operations
import workflow
from ehr_mapping import to_resource
from pipeline import connect, queue, AS_OF, FIELDS
from .design import Row, candidates, TODAY, LATER, FIRST


@dataclass
class State:
    rows: dict = field(default_factory=dict)
    next: dict = field(default_factory=dict)
    alerts: dict = field(default_factory=dict)
    missing: set = field(default_factory=set)
    pairs: set = field(default_factory=set)
    visible: dict = field(default_factory=dict)
    audit: set = field(default_factory=set)
    tasks: int = 0
    repairs: int = 0
    conflicts: int = 0
    blocked: int = 0


def requests(batch, case, seed):
    rng = Random(seed + 10000)
    for ref, deadline in batch.edits:
        omit, delay = rng.random(), rng.random()
        if omit >= case.p and not (case.delayed and delay < 0.5):
            yield ref, deadline


def sheet(batch, case, seed, basic):
    state = State()
    rng = Random(seed + 20000)
    source = {}

    # The reconciliation list comes from received messages, never the key.
    def transfer(events, hour):
        for row in events:
            ref = row.ref
            if ref not in source or row.stamp > source[ref].stamp:
                source[ref] = row
            skip, wrong, invalid, older = [rng.random() for _ in range(4)]
            state.tasks += 1
            if case.skip and skip < case.p:
                continue
            entry = row
            if case.typo and wrong < case.p:
                if invalid < 0.5:
                    if basic:
                        entry = row._replace(status="Pendng")
                    else:
                        state.repairs += 1
                else:
                    entry = row._replace(
                        status="Scheduled" if row.status == "Pending" else "Pending"
                    )
            if entry == row:
                state.audit.add((ref, row.stamp))
            old = state.rows.get(ref)
            if old and old.stamp > row.stamp and not (basic and older < case.p):
                continue
            if entry != old:
                state.visible[ref] = hour + 1
            state.rows[ref] = entry

    transfer(batch.intake, 0)
    races = Random(seed + 40000)
    for ref, deadline in requests(batch, case, seed):
        state.tasks += 1 + int(case.race)
        if ref not in state.rows or state.rows[ref].status != "Pending":
            continue
        state.next[ref] = deadline
        if case.race:
            if races.random() < case.p:
                state.next[ref] = TODAY if deadline == LATER else LATER
                state.conflicts += 1
            else:
                state.blocked += 1
    transfer(batch.changes, 26)
    transfer(batch.late, 28)
    for ref, r in source.items():
        if rng.random() < 0.5:
            state.tasks += 1
            if state.rows.get(ref) != r:
                state.repairs += 1
                state.rows[ref] = r
                state.visible[ref] = 32
    for r in state.rows.values():
        if basic:
            state.tasks += 1
        due = state.next.get(r.ref) or str(
            date.fromisoformat(r.created) + timedelta(days=7)
        )
        if (
            r.status == "Pending"
            and due <= TODAY
            and (not basic or rng.random() >= case.p)
        ):
            state.alerts[r.ref] = due
        for flag, yes in enumerate((not r.patient, not r.code, r.docs == "no")):
            if yes and (not basic or rng.random() >= case.p):
                state.missing.add((r.ref, flag))
    state.pairs = {
        pair
        for pair, a, b in candidates(state.rows.values())
        if (a.clinic, a.specialty, a.created) == (b.clinic, b.specialty, b.created)
        and (not basic or rng.random() >= case.p)
    }
    return state


def central(batch, case, seed, feed, port):
    state = State()
    # Sequential calls only. Reset between databases when no HTTP request is active.
    feed.__init__()
    with closing(connect(":memory:")) as db:
        operations.initialize(db)
        feed.append(map(to_resource, batch.intake))
        ehr_sync.sync_once(db, port)
        for ref, deadline in requests(batch, case, seed):
            snap = workflow.snapshot(operations.detail(db, ref))

            def write(day):
                workflow.save(
                    db,
                    snap,
                    "Sim",
                    "Task",
                    outcome="No response",
                    day=AS_OF - timedelta(days=1),
                    next_date=date.fromisoformat(day),
                )

            write(deadline)
            state.tasks += 1
            if case.race:
                state.tasks += 1
                try:
                    write(TODAY if deadline == LATER else LATER)
                except workflow.Conflict:
                    state.blocked += 1
                else:
                    state.conflicts += 1
        feed.append(map(to_resource, batch.changes))
        if case.outage:
            with patch.object(
                ehr_sync, "fetch", side_effect=ehr_sync.TemporaryFailure("offline")
            ) as mock:
                try:
                    ehr_sync.sync_once(db, port, retries=1, backoff=0)
                except ehr_sync.TemporaryFailure:
                    state.repairs += 1
                else:
                    raise AssertionError("Expected failed poll")
                assert mock.call_count == 2
        else:
            ehr_sync.sync_once(db, port)
        feed.append(map(to_resource, batch.late))
        if not case.outage:
            ehr_sync.sync_once(db, port)
        state.audit = set(
            db.execute(
                "select referral_id,source_utc from ehr_events where outcome!='rejected'"
            )
        )
        flagged = []
        duplicate = []
        for x in queue(db):
            r = Row(*(x[k] for k in FIELDS))
            state.rows[r.ref] = r
            state.visible[r.ref] = 0 if r.stamp == FIRST else 26
            if x["next_contact"]:
                state.next[r.ref] = x["next_contact"]
            if x["due"]:
                state.alerts[r.ref] = x["due_date"]
            if x["possible_duplicate"]:
                duplicate.append(r)
            if x["issues"]:
                flagged.append(r.ref)
            for i, label in enumerate(
                ("Missing patient ID", "Missing code", "Missing documents")
            ):
                if label in x["issues"]:
                    state.missing.add((r.ref, i))
        state.pairs = {
            pair
            for pair, a, b in candidates(duplicate)
            if (a.clinic, a.specialty, a.created) == (b.clinic, b.specialty, b.created)
        }
        # Exercise a real review write. Other inspections are capacity accounting.
        if flagged and case.capacity:
            snap = workflow.snapshot(operations.detail(db, min(flagged)))
            workflow.save(db, snap, "Sim", "Inspect", state="Under review")
            assert db.execute("select count(*) from review_history").fetchone() == (1,)
        if case.outage:
            assert ehr_sync.checkpoint(db)[0] == len(batch.intake)
            result = ehr_sync.sync_once(db, port)
            assert result["updated"] == len(batch.changes)
            assert ehr_sync.sync_once(db, port)["start"] == result["end"]
    return state
