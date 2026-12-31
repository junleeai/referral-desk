"""Worklist correctness, optimistic writes and source isolation."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import csv
from datetime import timedelta
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
import unittest

import operations as o
from pipeline import AS_OF, SAMPLE, UPDATE, CLINICS, connect, sync, queue, run
from workflow import save, snapshot, Conflict


def follow(db, token, alias="Staff A"):
    save(
        db,
        token,
        alias,
        "Left message",
        outcome="Left message",
        assigned="Staff B",
        day=AS_OF,
        next_date=AS_OF + timedelta(days=2),
    )


def race(factory, token):
    barrier = Barrier(2)

    def submit(alias):
        with closing(factory()) as db:
            barrier.wait(timeout=10)
            try:
                follow(db, token, alias)
                return "saved"
            except Conflict:
                return "conflict"

    with ThreadPoolExecutor(2) as pool:
        return sorted(pool.map(submit, ["Team A", "Team B"]))


class Operations(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)
        o.initialize(self.db)
        sync(self.db, SAMPLE)

    def test_pagination_and_clinics(self):
        for order in o.SORTS:
            pages = [o.page(self.db, o.Filters(sort=order), n, 10) for n in (1, 2)]
            self.assertEqual([len(x[2]) for x in pages], [10, 2])
            self.assertEqual(len({r["referral_id"] for p in pages for r in p[2]}), 12)
        for clinic in CLINICS:
            total, _, rows = o.page(self.db, o.Filters(clinic=clinic))
            self.assertEqual(total, o.overview(self.db, clinic=clinic)[0]["total"])
            self.assertEqual({r["clinic_id"] for r in rows}, {clinic})
        self.assertIsNone(o.detail(self.db, "REF001", "Clinic_B"))

    def test_filters_and_export(self):
        f = o.Filters(
            term="p105",
            clinic="Clinic_A",
            status="Pending",
            specialty="Neurology",
            issue="Possible duplicate",
            due="Due today",
            start=AS_OF - timedelta(days=7),
            end=AS_OF,
        )
        rows = list(csv.DictReader(io.StringIO(o.export_csv(self.db, f).decode("utf-8-sig"))))
        self.assertEqual([r["referral_id"] for r in rows], ["REF005", "REF006"])
        self.assertEqual(o.page(self.db, o.Filters(term="ref005", issue="Possible duplicate"))[0], 1)
        self.assertEqual(len(o.export_csv(self.db, o.Filters()).splitlines()), 13)
        self.assertEqual(o.page(self.db, o.Filters(term="%"))[0], 0)

    def test_reconciliation(self):
        t, c = o.overview(self.db)
        self.assertEqual(sum(r["total"] for r in c.values()), t["total"])
        self.assertEqual(t["pending"], 7)
        self.assertEqual((t["overdue"], t["today"], t["flagged"]), (2, 2, 5))
        self.assertEqual(sum(t[f"age{i}"] for i in range(5)), 12)
        for ref in queue(self.db):
            row = o.detail(self.db, ref["referral_id"])
            self.assertEqual(set(row["issues"].split(" / ")), set(ref["issues"].split(" / ")))
            self.assertEqual(row["timing"] in ("Due today", "Overdue"), ref["due"])

    def test_empty_and_invalid(self):
        with closing(connect(":memory:")) as db:
            o.initialize(db)
            self.assertEqual(o.overview(db)[0]["total"], 0)
            self.assertEqual(o.page(db, o.Filters()), (0, 1, []))
            self.assertEqual(o.monitor(db), ([], None, 0))
        for kw in [
            dict(sort="DROP"),
            dict(clinic="E"),
            dict(start=AS_OF, end=AS_OF - timedelta(days=1)),
        ]:
            with self.assertRaises(ValueError):
                o.Filters(**kw)
        with self.assertRaises(ValueError):
            o.page(self.db, o.Filters(), 0)
        with self.assertRaises(Conflict):
            follow(self.db, snapshot(o.detail(self.db, "REF010")))

    def test_history_and_source_change(self):
        token = snapshot(o.detail(self.db, "REF003"))
        follow(self.db, token)
        with self.assertRaises(Conflict):
            follow(self.db, token)
        before = snapshot(o.detail(self.db, "REF003"))
        sync(self.db, UPDATE)
        with self.assertRaises(Conflict):
            follow(self.db, before)
        self.assertEqual(o.detail(self.db, "REF003")["assigned_to"], "Staff B")
        self.assertEqual(len(o.history(self.db, "REF003")[1]), 1)
        self.assertEqual(o.history(self.db, "REF001")[1], [])

    def test_review_is_local_and_revisioned(self):
        before = queue(self.db)
        row = o.detail(self.db, "REF005")
        self.assertEqual(o.related(self.db, row)[0]["referral_id"], "REF006")
        for state in ("Under review", "Dismissed", "Open", "Resolved"):
            token = snapshot(o.detail(self.db, "REF005"))
            save(self.db, token, "Reviewer", "Checked", state=state)
            with self.assertRaises(Conflict):
                save(self.db, token, "Other", "Checked", state="Open")
        self.assertEqual(len(o.review_log(self.db, "referral", "REF005")), 4)
        self.assertEqual(o.page(self.db, o.Filters(review="Unresolved"))[0], 4)
        self.assertEqual(queue(self.db), before)

    def test_rejected_review(self):
        run(
            self.db,
            "INSERT INTO ehr_runs(run_id,state,started_utc,error,retries) VALUES ('r','failed','t','HTTP 503',2)",
        )
        run(
            self.db,
            """INSERT INTO ehr_events(position_id,run_id,received_utc,outcome,resource_hash,digest,reason,rejected_json)
                  VALUES (5,'r','t','rejected','a','b','Bad payload','{}')""",
        )
        self.db.commit()
        self.assertEqual(o.monitor(self.db)[0][0]["error"], "HTTP 503")
        self.assertEqual(o.monitor(self.db)[2], 1)
        token = snapshot(o.rejected(self.db)[1][0])
        save(self.db, token, "Staff", "Checked original", state="Resolved")
        self.assertEqual(o.monitor(self.db)[2], 0)
        self.assertEqual(o.rejected(self.db, "Resolved")[1][0]["rejected_json"], "{}")

    def test_concurrent_writes(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "local.db"
            with closing(connect(path)) as db:
                o.initialize(db)
                sync(db, SAMPLE)
                self.assertEqual(
                    race(lambda: connect(path), snapshot(o.detail(db, "REF003"))), ["conflict", "saved"]
                )
                self.assertEqual(len(o.history(db, "REF003")[1]), 1)
