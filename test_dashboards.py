"""Small independent synthetic fixtures run even without the full data release."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import csv
import io
import pandas as pd
import dashboards as d


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.data = pd.DataFrame(
            [
                ["A", "Cardiology", "2026-08-05", 1, 1, 0, 1, 1, 1, 1, 30],
                ["B", "Cardiology", "2026-10-11", 0, 0, 0, 1, 0, 1, 1, 0],
                ["A", "Neurology", "2026-09-11", 1, 0, 1, 0, 0, 0, 0, 7],
            ],
            columns="Clinic|Specialty|Created Date|Pending Flag|Overdue Flag|Today Flag|Quality Flag|Duplicate Flag|Missing Docs|Missing ID|Age Days".split(
                "|"
            ),
        )

    def test_denominators(self):
        x = d.metrics(self.data)
        self.assertEqual(
            list(x.values()),
            [3, 2, 1, 1, 2, 1, 2, 2 / 3, 1 / 2, 2 / 3, 2, 1, 1 / 3, 18.5, 1, 1, 1],
        )

    def test_filter_and_download(self):
        subset = d.cohort(self.data, ["A"], ["Cardiology"], ["2026-08-05"] * 2)
        rows = list(csv.DictReader(io.StringIO(d.export(subset).decode("utf-8-sig"))))
        self.assertEqual(rows, [{k: str(v) for k, v in self.data.iloc[0].items()}])
        self.assertEqual(
            len(d.cohort(self.data, [], [], ["2026-08-05", "2026-10-11"])), 3
        )

    def test_empty_and_no_pending(self):
        for dates in [[], ["2026-10-11"], ["2026-10-10"] * 2]:
            empty = d.cohort(self.data, [], [], dates)
            self.assertTrue(empty.empty)
            self.assertIsNone(d.metrics(empty)["pending_rate"])
        x = d.metrics(self.data.iloc[1:2])
        self.assertIsNone(x["avg"])
        self.assertIsNone(x["late_rate"])
        self.assertEqual(x["due"], 0)

    def test_pairing_and_interval(self):
        sample = pd.Series([0.0, 0.1] * 15)
        m, lo, hi = d.interval(sample)
        self.assertAlmostEqual(m, 5)
        self.assertAlmostEqual(hi - m, 2.04523 * 5 / (29**0.5))
        self.assertAlmostEqual(lo, 2 * m - hi)
        self.assertIsNone(d.interval(sample[:-1]))
        data = pd.DataFrame(
            {
                "Scenario": ["Moderate"] * 30,
                "Workflow": ["ReferralDesk"] * 30,
                "Seed": [5100] * 30,
            }
        )
        self.assertEqual(d.gaps(data), {})
        with self.assertRaises(ValueError):
            d.experiment(data)

    def test_missing_and_modified_files(self):
        with TemporaryDirectory() as root:
            name = "ReferralSnapshot.csv"
            with self.assertRaises(FileNotFoundError):
                d.load(name, Path(root))
            (Path(root) / name).write_text("wrong header")
            with self.assertRaises(ValueError):
                d.load(name, Path(root))
