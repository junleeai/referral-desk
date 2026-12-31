import unittest
from unittest.mock import patch
from contextlib import closing
from datetime import timedelta
import ehr_sync
from ehr_api import serve, create_app, Feed
from pipeline import connect, AS_OF
from study.design import generate, CASES, Row, FIRST, TODAY, Batch, Key
from study.arms import sheet, central, State
from study.scoring import score, ratio
from study.matching import predict


class Comparison(unittest.TestCase):
    def setUp(self):
        self.batch, self.key = generate(5100, 240)

    def test_isolation(self):
        b, k = self.batch, self.key
        self.assertEqual((b, k), generate(5100, 240))
        self.assertNotEqual(b, generate(5101, 240)[0])
        self.assertNotIn(k.future, b.intake + b.changes + b.late)
        self.assertEqual(len(k.pairs), 12)
        self.assertEqual(len(set(x for p in k.pairs for x in p)), 24)
        for ref, expected in k.latest.items():
            versions = [r for r in b.intake + b.changes + b.late if r.ref == ref]
            self.assertEqual(expected, max(versions, key=lambda r: r.stamp))
        self.assertTrue(any(r.status == "Cancelled" for r in b.changes))
        self.assertEqual(k.deadlines, dict(b.edits))
        cfg = CASES["Moderate"]
        before = sheet(b, cfg, 5100, True)
        k.latest.clear()
        self.assertEqual(before, sheet(b, cfg, 5100, True))

    def test_boundaries(self):
        a = Row(
            "A",
            "P",
            "Clinic_A",
            "Dermatology",
            "S01",
            str(AS_OF - timedelta(days=7)),
            "Pending",
            "yes",
            FIRST,
        )
        b = a._replace(ref="B", created=str(AS_OF - timedelta(days=6)))
        c = b._replace(ref="C", patient=None)
        self.assertEqual(predict([a, b, c], "W0"), set())
        self.assertEqual(predict([b, a, c], "W1"), {("A", "B")})
        self.assertEqual(predict([c, c], "W7"), set())
        cfg = CASES["Reference"]
        batch = Batch((a, b, c), (), (), ())
        st = sheet(batch, cfg, 1, True)
        self.assertEqual(st.alerts, {"A": TODAY})
        gold = Key({r.ref: r for r in batch.intake}, {}, frozenset(), None)
        metrics, _ = score(batch, gold, State(), cfg)
        self.assertEqual(metrics["miss_rate"], 1)
        self.assertEqual(metrics["stale_rate"], 1)
        self.assertIsNone(metrics["precision"])
        self.assertIsNone(ratio(0, 0))
        self.assertEqual(ratio(0, 5), 0)

    def test_perfect_and_failure(self):
        f = Feed()
        b, k = self.batch, self.key
        with serve(create_app(f)) as port:
            for name in ("Reference", "Offline", "Concurrent"):
                cfg = CASES[name]
                s = central(b, cfg, 5100, f, port)
                m, _ = score(b, k, s, cfg)
                if name == "Reference":
                    for basic in (True, False):
                        x = sheet(b, cfg, 5100, basic)
                        for field in (
                            "rows",
                            "next",
                            "alerts",
                            "missing",
                            "pairs",
                            "audit",
                        ):
                            self.assertEqual(getattr(x, field), getattr(s, field))
                    self.assertEqual(m["reconciliation"], 1)
                    self.assertEqual(m["missed"], 0)
                    self.assertEqual(s.pairs, predict(b.intake, "W0"))
                if name == "Offline":
                    self.assertEqual(m["stale"], len(b.changes))
                if name == "Concurrent":
                    self.assertGreater(m["blocked"], 0)
                    self.assertEqual(m["overwrites"], 0)

    def test_checkpoint_exception_rolls_back(self):
        f = Feed()
        from ehr_mapping import to_resource

        f.append(map(to_resource, self.batch.intake))
        with serve(create_app(f)) as port, closing(connect(":memory:")) as db:
            with patch.object(
                ehr_sync, "save_checkpoint", side_effect=RuntimeError("test")
            ):
                with self.assertRaises(RuntimeError):
                    ehr_sync.sync_once(db, port)
            self.assertEqual(
                db.execute("select count(*) from referrals").fetchone()[0], 0
            )
            self.assertEqual(ehr_sync.checkpoint(db)[0], 0)
            self.assertEqual(ehr_sync.sync_once(db, port)["inserted"], 240)
