"""Independent checks for the reproducible demonstration."""
import csv
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from analysis import generate_rows, summarize, validate, churned_at, run


class RetentionTest(unittest.TestCase):
    def test_deterministic_generation(self):
        self.assertEqual(generate_rows(), generate_rows())

    def test_90_day_boundary(self):
        row = {"signup_date": "2026-01-01", "churn_date": "2026-04-01"}
        self.assertTrue(churned_at(row, 90))
        self.assertFalse(churned_at(row, 89))
        self.assertFalse(churned_at({**row, "churn_date": ""}, 90))

    def test_summary_expected_counts(self):
        rows = generate_rows()
        s = summarize(rows)
        self.assertEqual(sum(churned_at(r, 90) for r in rows), 233)
        self.assertEqual(s["metrics"][1]["value"], "80.6%")
        self.assertEqual(s["metrics"][2]["value"], "19.4%")
        self.assertEqual(len(s["charts"]), 4)
        self.assertTrue(all(len(c["labels"]) == len(c["values"]) for c in s["charts"]))

    def test_reject_duplicate_and_bad_observation(self):
        rows = generate_rows()
        bad = deepcopy(rows)
        bad[1]["customer_id"] = bad[0]["customer_id"]
        with self.assertRaises(AssertionError):
            validate(bad)
        bad = deepcopy(rows)
        bad[0]["observation_end"] = "2026-01-02"
        with self.assertRaises(AssertionError):
            validate(bad)

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            s = run(tmp)
            self.assertEqual(s["metrics"][0]["value"], "1,200")
            with (Path(tmp) / "subscriptions.csv").open() as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1200)


if __name__ == "__main__":
    unittest.main()
