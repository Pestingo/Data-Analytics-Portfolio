#!/usr/bin/env python3
"""Reproducible payment operations and QA case study (synthetic data only)."""
from __future__ import annotations

import csv
import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA = BASE / "payment_attempts.csv"
SUMMARY = BASE / "summary.json"
SEED = 20261224
N = 4800
SLA_MS = 2000
FIELDS = [
    "attempt_id", "attempt_date", "channel", "payment_type", "amount_zar_cents",
    "status", "response_ms", "failure_reason", "ledger_check",
]

SCHEMA = """
CREATE TABLE payments (
  attempt_id TEXT PRIMARY KEY,
  attempt_date TEXT NOT NULL,
  channel TEXT NOT NULL CHECK (channel IN ('Mobile','Web','Branch','API')),
  payment_type TEXT NOT NULL CHECK (payment_type IN ('EFT','Bill payment','Internal transfer')),
  amount_zar_cents INTEGER NOT NULL CHECK (amount_zar_cents > 0),
  status TEXT NOT NULL CHECK (status IN ('Successful','Failed','Pending')),
  response_ms INTEGER NOT NULL CHECK (response_ms > 0),
  failure_reason TEXT NOT NULL,
  ledger_check TEXT NOT NULL CHECK (ledger_check IN ('Matched','Mismatch','Not applicable')),
  CHECK ((status = 'Failed' AND failure_reason <> '') OR (status <> 'Failed' AND failure_reason = '')),
  CHECK ((status = 'Successful' AND ledger_check <> 'Not applicable') OR (status <> 'Successful' AND ledger_check = 'Not applicable'))
)
"""

# Weighted rules deliberately create a plausible operational signal, not a forecast.
def generate(path: Path = DATA, seed: int = SEED, n: int = N) -> None:
    rng = random.Random(seed)
    start = date(2026, 1, 1)
    channel_weights = {"Mobile": 0.42, "Web": 0.28, "Branch": 0.12, "API": 0.18}
    rows = []
    for i in range(n):
        d = start + timedelta(days=rng.randrange(181))
        ch = rng.choices(list(channel_weights), list(channel_weights.values()))[0]
        typ = rng.choices(["EFT", "Bill payment", "Internal transfer"], [0.54, 0.26, 0.20])[0]
        fail = {"Mobile": .044, "Web": .032, "Branch": .024, "API": .082}[ch]
        # An injected API degradation during May is the intended anomaly.
        degraded = ch == "API" and d.month == 5
        if degraded:
            fail += .12
        pending = .018 + (.015 if degraded else 0)
        u = rng.random()
        status = "Failed" if u < fail else "Pending" if u < fail + pending else "Successful"
        reason = ""
        if status == "Failed":
            reason = rng.choices(
                ["Timeout", "Validation rejected", "Insufficient funds", "Service unavailable"],
                [0.64, .11, .08, .17] if degraded else [.29, .31, .28, .12],
            )[0]
        median = {"Mobile": 620, "Web": 520, "Branch": 390, "API": 790}[ch]
        response = max(45, int(rng.lognormvariate(0, .48) * median))
        if degraded:
            response += rng.randrange(900, 2600)
        if reason == "Timeout":
            response += rng.randrange(1800, 4800)
        ledger = "Not applicable"
        if status == "Successful":
            ledger = "Mismatch" if rng.random() < (.012 if degraded else .0035) else "Matched"
        # Cents are used to avoid floating-point currency rounding.
        amount = min(3_000_000, max(100, int(rng.lognormvariate(10.6, 1.1))))
        rows.append([f"PAY-{i+1:06d}", d.isoformat(), ch, typ, amount, status, response, reason, ledger])
    rows.sort(key=lambda x: (x[1], x[0]))
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)


def load(path: Path = DATA) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.executescript(SCHEMA)
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected CSV header")
        db.executemany(
            "INSERT INTO payments VALUES (?,?,?,?,?,?,?,?,?)",
            ((row["attempt_id"], row["attempt_date"], row["channel"], row["payment_type"],
              int(row["amount_zar_cents"]), row["status"], int(row["response_ms"]),
              row["failure_reason"], row["ledger_check"]) for row in reader)
        )
    return db


KPI_QUERY = """
SELECT COUNT(*) AS attempts,
       SUM(status='Successful') AS successful,
       SUM(status='Failed') AS failed,
       SUM(status='Pending') AS pending,
       SUM(response_ms > 2000) AS slow,
       SUM(ledger_check='Mismatch') AS mismatches,
       SUM(CASE WHEN status='Successful' THEN amount_zar_cents ELSE 0 END) AS settled_cents
FROM payments
"""
CHANNEL_QUERY = """
SELECT channel, COUNT(*) AS attempts,
       SUM(status='Failed') AS failed,
       ROUND(100.0 * SUM(status='Failed') / COUNT(*), 2) AS failure_pct,
       ROUND(100.0 * SUM(response_ms > 2000) / COUNT(*), 2) AS slow_pct
FROM payments
GROUP BY channel
ORDER BY failure_pct DESC
"""
MONTH_QUERY = """
SELECT substr(attempt_date,1,7) AS month, COUNT(*) AS attempts,
       SUM(status='Failed') AS failed,
       ROUND(100.0 * SUM(status='Failed') / COUNT(*), 2) AS failure_pct,
       ROUND(100.0 * SUM(response_ms > 2000) / COUNT(*), 2) AS slow_pct
FROM payments
GROUP BY month ORDER BY month
"""
API_QUERY = """
SELECT
  CASE WHEN substr(attempt_date,1,7)='2026-05' THEN 'May' ELSE 'Other months' END AS period,
  COUNT(*) AS attempts,
  SUM(status='Failed') AS failed,
  ROUND(100.0 * SUM(status='Failed') / COUNT(*),2) AS failure_pct,
  ROUND(100.0 * SUM(response_ms > 2000) / COUNT(*),2) AS slow_pct
FROM payments
WHERE channel='API'
GROUP BY period ORDER BY period
"""
FAILURE_QUERY = """
SELECT failure_reason, COUNT(*) AS n
FROM payments WHERE status='Failed'
GROUP BY failure_reason ORDER BY n DESC, failure_reason
"""


def pct(n: int, denominator: int) -> float:
    return round(n / denominator * 100, 2) if denominator else 0.0


def analyse(db: sqlite3.Connection) -> dict:
    k = dict(db.execute(KPI_QUERY).fetchone())
    channels = [dict(r) for r in db.execute(CHANNEL_QUERY)]
    months = [dict(r) for r in db.execute(MONTH_QUERY)]
    api = {r["period"]:dict(r) for r in db.execute(API_QUERY)}
    failures = [dict(r) for r in db.execute(FAILURE_QUERY)]
    may, other = api["May"], api["Other months"]
    top = channels[0]
    timeout = next(r for r in failures if r["failure_reason"] == "Timeout")
    timeout_share = pct(timeout["n"], k["failed"])
    # Ranking is computed from the SQL results rather than hard-coded.
    return {
      "id":"payments",
      "title":"Payment Operations & QA Analytics",
      "subtitle":"Find reliability bottlenecks and reconciliation exceptions in a fictional payments dataset.",
      "domain":"Financial services / operational analytics",
      "tools":["SQL","SQLite","Python","CSV","Data quality"],
      "source":"Synthetic teaching dataset: 4,800 simulated payment attempts, 1 January to 30 June 2026; deterministic seed 20261224. No customer or employer records.",
      "question":"Which channels and months show higher payment failure and response-time breaches, and what should a QA team investigate?",
      "metrics":[
        {"label":"Payment attempts", "value":f"{k['attempts']:,}", "detail":"Unique attempts; pending counted separately."},
        {"label":"Successful attempts", "value":f"{pct(k['successful'],k['attempts']):.2f}%", "detail":f"{k['successful']:,} of {k['attempts']:,} attempts"},
        {"label":"Failure rate", "value":f"{pct(k['failed'],k['attempts']):.2f}%", "detail":f"{k['failed']:,} failed; denominator is all attempts"},
        {"label":"Over 2-second threshold", "value":f"{pct(k['slow'],k['attempts']):.2f}%", "detail":f"{k['slow']:,} response times above 2,000 ms"},
        {"label":"Ledger mismatches", "value":f"{k['mismatches']:,}", "detail":f"{pct(k['mismatches'],k['successful']):.2f}% of successful attempts"}
      ],
      "charts":[
        {"title":"Failure rate by channel","unit":"%","labels":[r["channel"] for r in channels],"values":[r["failure_pct"] for r in channels],"type":"bar"},
        {"title":"Monthly failure rate","unit":"%","labels":[r["month"] for r in months],"values":[r["failure_pct"] for r in months],"type":"line"},
        {"title":"API response-time breaches: May vs other months","unit":"%","labels":["May","Other months"],"values":[may["slow_pct"],other["slow_pct"]],"type":"bar"},
        {"title":"Failure reasons","unit":"attempts","labels":[r["failure_reason"] for r in failures],"values":[r["n"] for r in failures],"type":"bar"}
      ],
      "findings":[
        f"{top['channel']} has the highest aggregate failure rate: {top['failure_pct']:.2f}% ({top['failed']}/{top['attempts']} attempts).",
        f"API failure rate in May is {may['failure_pct']:.2f}% ({may['failed']}/{may['attempts']}) versus {other['failure_pct']:.2f}% ({other['failed']}/{other['attempts']}) outside May. API response-time breaches are {may['slow_pct']:.2f}% vs {other['slow_pct']:.2f}%. The deterioration was injected into the simulated dataset.",
        f"Timeouts represent {timeout_share:.2f}% of failures ({timeout['n']}/{k['failed']}); there are also {k['mismatches']} reconciliation exceptions among successful attempts."
      ],
      "recommendations":[
        "Prioritise a controlled API timeout and retry/idempotency regression suite in a test environment; monitor rates by channel and period.",
        "Establish a response-time alert based on an agreed service-level target; the 2-second threshold here is illustrative.",
        "Investigate simulated reconciliation mismatches separately from payment failures; check that successful transactions have matching ledger entries."
      ],
      "method":[
        "Generate a deterministic, non-confidential CSV containing one row per payment attempt.",
        "Load CSV to SQLite with unique ID, status, reason and reconciliation constraints.",
        "Use GROUP BY and conditional aggregation to derive KPIs, channel rates, monthly trends and failure counts.",
        "Compare the simulated May API degradation with other months, including denominators; validate row counts and KPI reconciliations via automated tests."
      ],
      "files":[
        {"label":"Read project methodology","path":"README.md"},
        {"label":"Download synthetic CSV dataset","path":"payment_attempts.csv"},
        {"label":"Download reproducible SQL/Python script","path":"analysis.py"},
        {"label":"Download Colab notebook","path":"payment_operations.ipynb"},
        {"label":"Download automated tests","path":"test_analysis.py"}
      ]
    }


def main() -> dict:
    generate()
    with load() as db:
        summary = analyse(db)
    SUMMARY.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for metric in summary["metrics"]:
        print(f"{metric['label']}: {metric['value']} | {metric['detail']}")
    return summary


if __name__ == "__main__":
    main()
