"""Small synthetic fixtures for the acceptance checks. No generated files required."""

import unittest
from copy import deepcopy
from tableau.acceptance import clinic_values, reconcile


class ClinicAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.row = {
            "Status": "Pending",
            "Missing ID": "1",
            "Age Days": "30",
            "Overdue Flag": "1",
            "Today Flag": "0",
            "Missing Docs": "1",
            "Duplicate Flag": "0",
            "Quality Flag": "1",
        }

    def test_denominators_and_age_boundary(self):
        closed = {
            **self.row,
            "Status": "Completed",
            "Overdue Flag": "0",
            "Age Days": "60",
        }
        values = clinic_values([self.row, closed])
        self.assertEqual(values["Pending missing ID"], "1")
        self.assertEqual(values["Pending rate"], "50.00%")
        self.assertEqual(values["Overdue rate"], "100.00%")
        self.assertEqual(values["Pending 30+"], "1")
        self.assertEqual(values["Mean pending age"], "30.0 d")
        self.assertEqual(values["Missing docs"], "2")

    def test_no_pending(self):
        values = clinic_values(
            [{**self.row, "Status": "Scheduled", "Overdue Flag": "0"}]
        )
        self.assertEqual(values["Overdue rate"], "—")
        self.assertEqual(values["Mean pending age"], "—")
        self.assertEqual(values["Pending missing ID"], "0")

    def test_wrong_clinic_even_with_correct_total(self):
        expected = [
            [
                ["Clinic", "Pending missing ID"],
                ["B", "85"],
                ["C", "67"],
                ["Total", "152"],
            ]
        ]
        actual = deepcopy(expected)
        reconcile(actual, expected)
        reconcile(actual, expected)
        for i, wrong in [(1, "65"), (2, "58")]:
            actual = deepcopy(expected)
            actual[0][i][1] = wrong
            with self.assertRaisesRegex(ValueError, "Pending missing ID"):
                reconcile(actual, expected)
        with self.assertRaises(ValueError):
            reconcile([expected[0][:-1]], expected)
