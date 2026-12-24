"""Data validation and independent KPI checks. Run: python -m unittest -v."""
import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

from analysis import generate_csv, load_records, no_show_rate, summarize, N


class AppointmentAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "appointments.csv"
        generate_csv(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_dataset_is_reproducible(self):
        duplicate = self.path.with_name("duplicate.csv")
        generate_csv(duplicate)
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).digest(),
                         hashlib.sha256(duplicate.read_bytes()).digest())
        self.assertEqual(len(load_records(self.path)), N)

    def test_kpi_matches_independent_counts(self):
        with self.path.open(newline="", encoding="utf-8") as f:
            raw = list(csv.DictReader(f))
        attended = sum(row["status"] == "attended" for row in raw)
        missed = sum(row["status"] == "no_show" for row in raw)
        cancelled = sum(row["status"] == "cancelled" for row in raw)
        self.assertEqual((attended, missed, cancelled), (1388, 292, 120))
        self.assertEqual(attended + missed + cancelled, len(raw))
        count, eligible, rate = no_show_rate(load_records(self.path))
        self.assertEqual((count, eligible), (missed, attended + missed))
        self.assertAlmostEqual(rate, 100 * missed / (attended + missed))
        summary = summarize(load_records(self.path))
        self.assertEqual(summary["metrics"][2]["value"], "17.4%")

    def test_cancellations_excluded(self):
        sample = [{"status": status} for status in
                  ["attended", "attended", "no_show", "cancelled"]]
        self.assertAlmostEqual(no_show_rate(sample)[2], 100 / 3)

    def test_rejects_duplicate_appointment_id(self):
        text = self.path.read_text(encoding="utf-8")
        self.path.write_text(text + text.splitlines()[1] + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            load_records(self.path)

    def test_chart_data_consistent(self):
        summary = summarize(load_records(self.path))
        for chart in summary["charts"]:
            self.assertEqual(len(chart["labels"]), len(chart["values"]))
            self.assertTrue(all(0 <= value <= 100 for value in chart["values"]))
        self.assertEqual(summary["charts"][0]["values"], [10.5, 12.2, 22.1, 27.5])
        self.assertEqual(summary["charts"][2]["values"], [15.0, 25.7])


if __name__ == "__main__":
    unittest.main()
