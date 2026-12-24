#!/usr/bin/env python3
"""Reproducible cohort analysis of fictional subscription customers.

Run with Python 3.10+: python analysis.py
All records are generated locally; no real customer information is used.
"""
from __future__ import annotations

import csv
import json
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

SEED = 20261224
OBSERVATION_END = date(2026, 9, 30)
COHORTS = [date(2026, month, 1) for month in range(1, 7)]
ROWS_PER_COHORT = 200
FIELDS = [
    "customer_id", "signup_date", "plan", "channel",
    "first_30d_sessions", "engagement_band", "churn_date", "observation_end",
]


def generate_rows() -> list[dict]:
    """Create deterministic, entirely fictional subscription journeys."""
    rng = random.Random(SEED)
    rows = []
    for cohort_idx, cohort in enumerate(COHORTS):
        for i in range(ROWS_PER_COHORT):
            signup = cohort + timedelta(days=rng.randint(0, 27))
            plan = rng.choices(["Basic", "Plus", "Premium"], weights=[50, 35, 15])[0]
            channel = rng.choices(["Organic", "Paid ads", "Referral"], weights=[40, 37, 23])[0]
            band = rng.choices(["Low", "Medium", "High"], weights=[25, 45, 30])[0]
            sessions = rng.randint(*{"Low": (0, 3), "Medium": (4, 11), "High": (12, 30)}[band])
            # The scenario intentionally varies simulated churn risk by segment.
            p90 = {"Low": .34, "Medium": .17, "High": .07}[band]
            p90 += {"Basic": .035, "Plus": 0, "Premium": -.035}[plan]
            p90 += {"Organic": 0, "Paid ads": .035, "Referral": -.03}[channel]
            p90 -= .006 * cohort_idx
            p90 = max(.02, min(.95, p90))
            # All events occur after day 30, so the engagement window is complete.
            if rng.random() < p90:
                churn = signup + timedelta(days=rng.randint(31, 90))
            elif rng.random() < .10:
                candidate = signup + timedelta(days=rng.randint(91, 180))
                churn = candidate if candidate <= OBSERVATION_END else None
            else:
                churn = None

            rows.append({
                "customer_id": f"DEMO-{cohort_idx * ROWS_PER_COHORT + i + 1:04d}",
                "signup_date": signup.isoformat(),
                "plan": plan,
                "channel": channel,
                "first_30d_sessions": sessions,
                "engagement_band": band,
                "churn_date": churn.isoformat() if churn else "",
                "observation_end": OBSERVATION_END.isoformat(),
            })
    return rows


def validate(rows: list[dict]) -> None:
    """Check one record per customer, eligibility, and temporal consistency."""
    assert len(rows) == ROWS_PER_COHORT * len(COHORTS)
    assert len({r["customer_id"] for r in rows}) == len(rows)
    assert all(r["customer_id"].startswith("DEMO-") for r in rows)
    for row in rows:
        signup = date.fromisoformat(row["signup_date"])
        cutoff = date.fromisoformat(row["observation_end"])
        assert cutoff == OBSERVATION_END
        assert (cutoff - signup).days >= 90
        assert row["plan"] in {"Basic", "Plus", "Premium"}
        assert row["channel"] in {"Organic", "Paid ads", "Referral"}
        n = int(row["first_30d_sessions"])
        expected_band = "Low" if n <= 3 else "Medium" if n <= 11 else "High"
        assert 0 <= n <= 30 and row["engagement_band"] == expected_band
        if row["churn_date"]:
            event = date.fromisoformat(row["churn_date"])
            assert 31 <= (event - signup).days
            assert event <= cutoff


def churned_at(row: dict, days: int) -> bool:
    """Return true if cancellation occurred on or before the specified day."""
    return bool(row["churn_date"]) and (
        date.fromisoformat(row["churn_date"]) - date.fromisoformat(row["signup_date"])
    ).days <= days


def group_rates(rows: list[dict], key, *, retention: bool = False) -> dict:
    """Calculate 90-day outcomes with the eligible group's own denominator."""
    groups = defaultdict(list)
    for row in rows:
        groups[key(row)].append(row)
    out = {}
    for label, group in groups.items():
        churn = sum(churned_at(row, 90) for row in group)
        events = len(group) - churn if retention else churn
        out[label] = {
            "n": len(group),
            "events": events,
            "rate": 100 * events / len(group),
        }
    return out


def summarize(rows: list[dict]) -> dict:
    validate(rows)
    n = len(rows)
    churn = sum(churned_at(r, 90) for r in rows)
    retention = n - churn
    cohort_rates = group_rates(rows, lambda r: r["signup_date"][:7], retention=True)
    engagement = group_rates(rows, lambda r: r["engagement_band"])
    plan = group_rates(rows, lambda r: r["plan"])
    channel = group_rates(rows, lambda r: r["channel"])
    low = engagement["Low"]
    high = engagement["High"]
    gap = low["rate"] - high["rate"]
    worst_channel = max(channel, key=lambda k: channel[k]["rate"])
    best_channel = min(channel, key=lambda k: channel[k]["rate"])
    best_cohort = max(cohort_rates, key=lambda k: cohort_rates[k]["rate"])
    lowest_cohort = min(cohort_rates, key=lambda k: cohort_rates[k]["rate"])

    def chart(title, unit, labels, group, type_="bar"):
        return {
            "title": title, "unit": unit, "labels": labels,
            "values": [round(group[k]["rate"], 1) for k in labels], "type": type_,
        }

    # Cross-check independently that the rates reconstruct the global totals.
    assert sum(v["n"] for v in engagement.values()) == n
    assert sum(v["events"] for v in engagement.values()) == churn
    assert sum(v["events"] for v in cohort_rates.values()) == retention
    assert sum(v["events"] for v in plan.values()) == churn
    assert sum(v["events"] for v in channel.values()) == churn

    return {
        "id": "retention",
        "title": "Subscription Customer Retention",
        "subtitle": "Cohort and engagement analysis",
        "domain": "Customer analytics",
        "tools": ["Python", "CSV", "Cohort analysis"],
        "source": "Synthetic demonstration data only: 1,200 fictional subscriptions, seeded generator, January–June 2026. No real customer data.",
        "question": "Which subscription cohorts and customer segments exhibit the highest 90-day churn, and where should retention experiments be prioritized?",
        "metrics": [
            {"label": "Eligible subscribers", "value": f"{n:,}", "detail": "All observed for at least 90 days"},
            {"label": "90-day retention", "value": f"{100 * retention / n:.1f}%", "detail": f"{retention:,} of {n:,} remained subscribed at day 90"},
            {"label": "90-day churn", "value": f"{100 * churn / n:.1f}%", "detail": f"{churn:,} cancellations within 90 days"},
            {"label": "Engagement churn gap", "value": f"{gap:.1f} pp", "detail": "Low minus high first-30-day engagement"},
        ],
        "charts": [
            chart("90-day retention by signup cohort", "%", sorted(cohort_rates), cohort_rates, "line"),
            chart("90-day churn by first-30-day engagement", "%", ["Low", "Medium", "High"], engagement),
            chart("90-day churn by subscription plan", "%", ["Basic", "Plus", "Premium"], plan),
            chart("90-day churn by acquisition channel", "%", ["Organic", "Paid ads", "Referral"], channel),
        ],
        "findings": [
            f"Low-engagement customers recorded {low['rate']:.1f}% 90-day churn ({low['events']}/{low['n']}) versus {high['rate']:.1f}% ({high['events']}/{high['n']}) for high engagement, a {gap:.1f} percentage-point gap.",
            f"{worst_channel} had {channel[worst_channel]['rate']:.1f}% churn ({channel[worst_channel]['events']}/{channel[worst_channel]['n']}) versus {channel[best_channel]['rate']:.1f}% ({channel[best_channel]['events']}/{channel[best_channel]['n']}) for {best_channel}.",
            f"Signup cohort retention ranged from {cohort_rates[lowest_cohort]['rate']:.1f}% in {lowest_cohort} to {cohort_rates[best_cohort]['rate']:.1f}% in {best_cohort}; each cohort contains {ROWS_PER_COHORT} eligible subscriptions.",
        ],
        "recommendations": [
            "Test an onboarding reminder or guided setup for customers with 0–3 sessions in their first 30 days. Compare randomized groups on 90-day retention and opt-out rates.",
            f"Investigate onboarding quality and acquisition mix for {worst_channel} before changing channel budgets. This simulated association is not evidence of a causal marketing effect.",
            "Track 90-day retention cohorts monthly with fixed follow-up windows. Review segment sample sizes and confidence intervals before interpreting changes.",
        ],
        "method": [
            "Generate a fixed-seed synthetic subscription history and validate unique IDs, cohort eligibility, engagement band, and date ordering.",
            "Use signup date + 90 days as the evaluation endpoint. Restrict the denominator to customers with at least 90 days of observation; count cancellations through day 90 inclusively.",
            "Group customers by signup month, first-30-day engagement, plan, and acquisition channel; derive cancellation counts, cohort retention and segment churn rates.",
            "Cross-check every grouped total against global counts. Patterns are intentionally simulated; no causal or population-level claims can be made.",
        ],
        "files": [
            {"label": "Download synthetic dataset", "path": "subscriptions.csv"},
            {"label": "Python analysis", "path": "analysis.py"},
            {"label": "Colab notebook", "path": "analysis.ipynb"},
            {"label": "Project documentation", "path": "README.md"},
            {"label": "Validation tests", "path": "test_analysis.py"},
        ],
    }


def run(output_dir: str | Path = ".") -> dict:
    """Generate the CSV, reload it, validate it, and export computed results."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    with (output / "subscriptions.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(generate_rows())
    with (output / "subscriptions.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    summary = summarize(rows)
    (output / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return summary


if __name__ == "__main__":
    result = run(Path(__file__).resolve().parent)
    print(json.dumps({"metrics": result["metrics"], "findings": result["findings"]}, indent=2))
    print("Validation checks passed.")
