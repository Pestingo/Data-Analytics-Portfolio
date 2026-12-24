"""Synthetic appointment operations case study.

Reproduce the data and analysis:
    python analysis.py --generate
Reanalyse the included data:
    python analysis.py
Relies only on the Python standard library.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

SEED = 20261224
N = 1800
START = date(2026, 1, 1)
DAYS = (date(2026, 7, 1) - START).days
FIELDS = (
    "appointment_id",
    "booking_date",
    "appointment_date",
    "lead_days",
    "reminder_sent",
    "service",
    "status",
)
GROUPS = ("0–2 days", "3–7 days", "8–14 days", "15+ days")
MONTHS = tuple(f"2026-{m:02d}" for m in range(1, 7))
OUTCOMES = {"attended", "no_show", "cancelled"}


def lead_group(days: int) -> str:
    if days <= 2:
        return GROUPS[0]
    if days <= 7:
        return GROUPS[1]
    if days <= 14:
        return GROUPS[2]
    return GROUPS[3]


def generate_csv(path: Path) -> None:
    """Write reproducible, entirely fictional operational records.

    Reminder status and lead time affect the *simulation design*. They do not
    estimate real-world effects. These rows represent appointment slots; there
    are no names, patient records or personal identifiers.
    """
    rng = random.Random(SEED)
    records = []
    for index in range(1, N + 1):
        appointment = START + timedelta(days=rng.randrange(DAYS))
        lead = rng.choices([0, 1, 2, 3, 5, 7, 9, 12, 14, 18, 24, 30],
            weights=[4, 6, 9, 10, 12, 13, 10, 10, 7, 7, 7, 5])[0]
        reminder_sent = rng.random() < (0.65 if lead <= 2 else 0.82)
        service = rng.choices(["General consultation", "Follow-up", "Routine check"],
            weights=[55, 30, 15])[0]
        cancel_probability = 0.06 + 0.0015 * lead
        cancel = rng.random() < cancel_probability
        no_show_probability = (
            0.06 + 0.008 * min(lead, 30)
            + (0.09 if not reminder_sent else 0)
            + (0.018 if service == "General consultation" else 0)
        )
        missed = rng.random() < no_show_probability
        status = "cancelled" if cancel else ("no_show" if missed else "attended")
        records.append({
            "appointment_id": f"APT-{index:04d}",
            "booking_date": (appointment - timedelta(days=lead)).isoformat(),
            "appointment_date": appointment.isoformat(),
            "lead_days": lead,
            "reminder_sent": "yes" if reminder_sent else "no",
            "service": service,
            "status": status,
        })
    records.sort(key=lambda row: (row["appointment_date"], row["appointment_id"]))
    with path.open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)


def load_records(path: Path) -> list[dict]:
    """Validate schema, IDs, dates, outcomes and data completeness."""
    with path.open(newline="", encoding="utf-8") as src:
        reader = csv.DictReader(src)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Unexpected input columns")
        rows = list(reader)
    if not rows:
        raise ValueError("CSV is empty")
    ids = set()
    for row in rows:
        if any(row.get(key) in ("", None) for key in FIELDS):
            raise ValueError("Missing field")
        if row["appointment_id"] in ids:
            raise ValueError("Duplicate appointment ID")
        ids.add(row["appointment_id"])
        booking = date.fromisoformat(row["booking_date"])
        appointment = date.fromisoformat(row["appointment_date"])
        lead = int(row["lead_days"])
        if lead < 0 or (appointment - booking).days != lead:
            raise ValueError("Invalid lead time")
        if not START <= appointment < START + timedelta(days=DAYS):
            raise ValueError("Appointment outside analysis period")
        if row["reminder_sent"] not in {"yes", "no"} or row["status"] not in OUTCOMES:
            raise ValueError("Invalid categorical value")
        row["lead_days"] = lead
    return rows


def no_show_rate(rows: list[dict]) -> tuple[int, int, float]:
    """No-show rate: no shows / (attended + no show), excluding cancellations."""
    eligible = [row for row in rows if row["status"] != "cancelled"]
    missed = sum(row["status"] == "no_show" for row in eligible)
    return missed, len(eligible), 100 * missed / len(eligible) if eligible else 0.0


def summarize(rows: list[dict]) -> dict:
    counts = Counter(row["status"] for row in rows)
    missed, eligible, overall = no_show_rate(rows)
    by_lead = defaultdict(list)
    by_month = defaultdict(list)
    by_reminder = defaultdict(list)
    for row in rows:
        by_lead[lead_group(row["lead_days"])].append(row)
        by_month[row["appointment_date"][:7]].append(row)
        by_reminder[row["reminder_sent"]].append(row)
    lead_stats = [no_show_rate(by_lead[group]) for group in GROUPS]
    month_stats = [no_show_rate(by_month[month]) for month in MONTHS]
    sent = no_show_rate(by_reminder["yes"])
    unsent = no_show_rate(by_reminder["no"])
    coverage = 100 * len(by_reminder["yes"]) / len(rows)
    high = max(range(len(GROUPS)), key=lambda i: lead_stats[i][2])
    low = min(range(len(GROUPS)), key=lambda i: lead_stats[i][2])

    return {
        "id": "appointments",
        "title": "Missed appointments & clinic capacity",
        "subtitle": "An appointment-booking operations case study",
        "domain": "Healthcare operations",
        "tools": ["Python", "CSV", "Descriptive analytics", "Data quality"],
        "source": f"Fully synthetic dataset: {len(rows):,} fictional appointment slots, Jan–Jun 2026 (seed {SEED}). No real clinic or patient records.",
        "question": "Which booking lead times and reminder groups show higher missed-appointment rates in this simulated clinic?",
        "metrics": [
            {"label": "Booked slots", "value": f"{len(rows):,}", "detail": "Includes cancelled bookings"},
            {"label": "Attended", "value": f"{counts['attended']:,}", "detail": f"{counts['attended'] / eligible * 100:.1f}% of non-cancelled slots"},
            {"label": "No-show rate", "value": f"{overall:.1f}%", "detail": f"{missed:,} missed / {eligible:,} non-cancelled slots"},
            {"label": "Cancellations", "value": f"{counts['cancelled']:,}", "detail": f"{counts['cancelled'] / len(rows) * 100:.1f}% of all booked slots"},
            {"label": "Reminder coverage", "value": f"{coverage:.1f}%", "detail": f"{len(by_reminder['yes']):,} bookings marked sent"},
        ],
        "charts": [
            {
                "title": "No-show rate by booking lead time",
                "unit": "%",
                "labels": list(GROUPS),
                "values": [round(stat[2], 1) for stat in lead_stats],
                "type": "bar",
            },
            {
                "title": "Monthly no-show rate",
                "unit": "%",
                "labels": ["Jan", "Feb", "Mar", "Apr", "May", "Jun"],
                "values": [round(stat[2], 1) for stat in month_stats],
                "type": "line",
            },
            {
                "title": "No-show rate by reminder status",
                "unit": "%",
                "labels": ["Reminder sent", "No reminder"],
                "values": [round(sent[2], 1), round(unsent[2], 1)],
                "type": "bar",
            },
        ],
        "findings": [
            f"The {GROUPS[high]} lead-time group had the highest no-show rate ({lead_stats[high][2]:.1f}%, {lead_stats[high][0]}/{lead_stats[high][1]}), compared with {lead_stats[low][2]:.1f}% ({lead_stats[low][0]}/{lead_stats[low][1]}) for {GROUPS[low]}.",
            f"Bookings without a reminder had a {unsent[2]:.1f}% no-show rate ({unsent[0]}/{unsent[1]}), compared with {sent[2]:.1f}% ({sent[0]}/{sent[1]}) when a reminder was sent. This is an association in simulated data, not evidence that reminders prevent no-shows.",
            f"{missed:,} of {eligible:,} non-cancelled bookings were missed. {counts['cancelled']:,} cancellations were tracked separately rather than included in the no-show denominator.",
        ],
        "recommendations": [
            "In a real evaluation, examine longer-lead bookings for opportunities to improve booking confirmation and rescheduling.",
            "Investigate gaps in reminder coverage and run a controlled test before attributing attendance improvements to reminders.",
            "Monitor no-show and cancellation rates separately, with group sample sizes shown alongside rates.",
        ],
        "method": [
            "Generate fictional data with a fixed seed; no patient data or medical predictions.",
            "Validate unique IDs, complete fields, dates, lead times and outcome categories.",
            "Calculate no-show rates only among attended and missed appointments; cancelled appointments have a separate denominator.",
            "Group rates by lead time, month and reminder status, and compare with descriptive counts.",
            "Limitations: relationships are built into the simulated generator; no adjustment for confounding, statistical inference, clinical decision or real-world conclusion is justified.",
        ],
        "files": [
            {"label": "Synthetic booking dataset (CSV)", "path": "appointments.csv"},
            {"label": "Reproducible Python analysis", "path": "analysis.py"},
            {"label": "Google Colab notebook", "path": "analysis.ipynb"},
            {"label": "Project documentation", "path": "README.md"},
            {"label": "Analysis results (JSON)", "path": "summary.json"},
            {"label": "Data quality tests", "path": "test_analysis.py"},
        ],
    }


def run() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--generate", action="store_true", help="Regenerate the included synthetic CSV")
    parser.add_argument("--input", type=Path, default=Path(__file__).parent / "appointments.csv")
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "summary.json")
    args = parser.parse_args()
    if args.generate:
        generate_csv(args.input)
    summary = summarize(load_records(args.input))
    args.output.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("Validated and analysed", args.input.name)
    for item in summary["metrics"]:
        print(f"{item['label']}: {item['value']} ({item['detail']})")


if __name__ == "__main__":
    run()
