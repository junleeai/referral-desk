import csv
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from evaluate import evaluate, predicted_pairs, score, workload
from generate import generate
from pipeline import AS_OF, CLINICS, FIELDS, ROOT
from verify_milestone import verify_runs


class Benchmark(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.folder = self.base / "test"

    def read(self, name):
        return json.loads((self.folder / name).read_text(encoding="utf-8"))

    def test_seed_and_end_to_end(self):
        with patch.dict("os.environ", {"DATABASE_URL": "must-not-be-used"}):
            verify_runs(self.base, 240)

    def test_contract_and_independent_groups(self):
        generate(1000, 7, self.folder)
        with (self.folder / "initial.csv").open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            self.assertEqual(reader.fieldnames, FIELDS)
            rows = list(reader)
        by_id = {r["referral_id"]: r for r in rows}
        self.assertEqual((len(rows), len(by_id)), (1000, 1000))
        self.assertEqual({r["clinic_id"] for r in rows}, set(CLINICS))
        for r in rows:
            stamp = datetime.fromisoformat(r["updated_at_utc"].replace("Z", "+00:00"))
            self.assertEqual(stamp.tzinfo, timezone.utc)
            self.assertLessEqual(date.fromisoformat(r["created_date"]), stamp.date())
            self.assertLessEqual(stamp.date(), AS_OF)
        truth = self.read("truth.json")
        patients = set()
        for kind, pairs in truth["pairs"].items():
            self.assertTrue(pairs)
            for x, y in pairs:
                a, b = by_id[x], by_id[y]
                self.assertNotEqual(x, y)
                self.assertTrue(a["patient_id"])
                self.assertNotIn(a["patient_id"], patients)
                patients.add(a["patient_id"])
                self.assertEqual(a["patient_id"], b["patient_id"])
                self.assertEqual(a["clinic_id"], b["clinic_id"])
                self.assertEqual(a["specialty"] != b["specialty"], kind == "different_specialty")
                offset = abs(date.fromisoformat(a["created_date"])-date.fromisoformat(b["created_date"]))
                self.assertIn(offset.days, (1, 2, 3) if kind == "shifted" else (0,))
        self.assertEqual(sum(r["patient_id"] in patients for r in rows), 2*len(patients))
        missing = truth["missing"]
        self.assertTrue(set.intersection(*(set(ids) for ids in missing.values())))
        for key, field, value in (("patient_id", "patient_id", ""), ("code", "diagnosis_code", ""),
                                  ("documents", "documents_complete", "no")):
            self.assertEqual(set(missing[key]), {r["referral_id"] for r in rows if r[field] == value})

    def test_minimum_and_boundary(self):
        with self.assertRaises(ValueError):
            generate(11, 42, self.folder)
        generate(12, 42, self.folder)
        data = evaluate(self.folder)
        self.assertEqual(data["sync"]["boundary_due_by_age"], {"6": False, "7": True, "8": True})
        self.assertEqual(data["sync"]["final_versions"], 14)
        self.assertEqual(data["sync"]["final_rows"], 13)
        self.assertTrue(data["sync"]["action_preserved"])
        self.assertTrue(data["sync"]["rollback_verified"])
        rules = data["initial"]["rules"]
        self.assertEqual(rules["Duplicate pairs"], dict(tp=1, fp=1, fn=1, predicted=2,
                                                       actual=2, precision=.5, recall=.5))
        self.assertEqual(rules["Duplicate rows"]["predicted"], 4)
        self.assertIsNone(rules["Shifted pairs"]["precision"])
        self.assertEqual(rules["Shifted pairs"]["recall"], 0)
        self.assertEqual(data["initial"]["controls"]["different_specialty"]["flagged"], 0)
        for label in ("Missing patient ID", "Missing code", "Missing documents"):
            self.assertEqual(rules[label]["precision"], 1)
            self.assertEqual(rules[label]["recall"], 1)
        later = evaluate(self.folder, AS_OF+timedelta(days=1))
        self.assertTrue(later["sync"]["boundary_due_by_age"]["6"])
        self.assertEqual(later["initial"]["rules"], rules)

    def test_pair_partitions_and_zero_denominators(self):
        def row(ref, patient):
            return dict(referral_id=ref, patient_id=patient, possible_duplicate=1,
                        clinic_id="Clinic_A", specialty="Cardiology", created_date="2026-10-10")
        rows = [row(i, "P1") for i in "cab"] + [row(i, "P2") for i in "ed"]
        rows += [row(i, None) for i in "fg"]
        self.assertEqual(predicted_pairs(rows), set(combinations("abc", 2)) | {("d", "e")})
        self.assertIsNone(score(set(), set())["recall"])
        self.assertIsNone(workload([])["pending_share"])
        self.assertIsNone(workload([dict(status="Completed", due=False, issues="")])["due_share"])

    def test_edited_files_and_expected_counts(self):
        generate(24, 42, self.folder)
        generate(24, 42, self.folder)
        with self.assertRaises(FileExistsError):
            generate(24, 43, self.folder)
        manifest = self.read("manifest.json")
        manifest["expected"]["updates"]["stale"] = 2
        (self.folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "updates mismatch"):
            evaluate(self.folder)
        (self.folder / "truth.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            evaluate(self.folder)
        self.assertFalse((self.folder / "summary.json").exists())

    def test_protect_fixtures_and_symlinks(self):
        link = self.base / "alias"
        link.symlink_to(ROOT / "data", target_is_directory=True)
        for dest in (ROOT, ROOT / "outputs", ROOT / "generated/../data", link / "child"):
            with self.assertRaises(ValueError):
                generate(12, 0, dest)
            with self.assertRaises(ValueError):
                evaluate(dest)
        self.folder.mkdir()
        (self.folder / "updates.csv").symlink_to(ROOT / "data/updates.csv")
        with self.assertRaises(ValueError):
            generate(12, 0, self.folder)

    def test_preserve_manual_report_edits(self):
        generate(12, 0, self.folder)
        evaluate(self.folder)
        path = self.folder / "report.md"
        path.write_text("Personal notes", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            evaluate(self.folder)
        self.assertEqual(path.read_text(encoding="utf-8"), "Personal notes")


if __name__ == "__main__":
    unittest.main()
