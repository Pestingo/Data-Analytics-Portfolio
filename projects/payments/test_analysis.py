"""Run: python -m unittest -v test_analysis.py (through the entry point)."""
import tempfile
import unittest
from pathlib import Path
from analysis import generate, load, analyse, N, KPI_QUERY, CHANNEL_QUERY, MONTH_QUERY, FAILURE_QUERY


class PaymentAnalyticsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.temp.name) / "data.csv"
        generate(cls.path)
        cls.db = load(cls.path)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()
        cls.temp.cleanup()

    def test_deterministic(self):
        second = self.path.with_name("second.csv")
        generate(second)
        self.assertEqual(self.path.read_bytes(), second.read_bytes())

    def test_record_and_date_constraints(self):
        n, unique, start, end = self.db.execute(
            "SELECT COUNT(*),COUNT(DISTINCT attempt_id),MIN(attempt_date),MAX(attempt_date) FROM payments"
        ).fetchone()
        self.assertEqual((n, unique), (N, N))
        self.assertGreaterEqual(start, "2026-01-01")
        self.assertLessEqual(end, "2026-06-30")

    def test_status_and_failure_reconcile(self):
        k = self.db.execute(KPI_QUERY).fetchone()
        self.assertEqual(k["successful"] + k["failed"] + k["pending"], N)
        self.assertEqual(sum(r["n"] for r in self.db.execute(FAILURE_QUERY)), k["failed"])

    def test_group_allocation_and_rate_bounds(self):
        for query in (CHANNEL_QUERY, MONTH_QUERY):
            rows = list(self.db.execute(query))
            self.assertEqual(sum(r["attempts"] for r in rows), N)
            self.assertTrue(all(0 <= r["failure_pct"] <= 100 for r in rows))
        self.assertEqual(len(list(self.db.execute(MONTH_QUERY))), 6)

    def test_injected_anomaly_and_summary(self):
        report = analyse(self.db)
        api = next(c for c in report["charts"] if c["title"].startswith("API response"))
        self.assertGreater(api["values"][0], api["values"][1])
        self.assertEqual(len(report["charts"]), 4)
        for chart in report["charts"]:
            self.assertEqual(len(chart["labels"]), len(chart["values"]))


if __name__ == "__main__":
    unittest.main()
