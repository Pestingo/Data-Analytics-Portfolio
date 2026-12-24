# Subscription Customer Retention

**Portfolio demonstration | Synthetic data only**

## Business question

A fictional subscription business wants to know which signup cohorts and customer segments have the largest 90-day cancellation rates. Can we identify sensible priorities for onboarding experiments without confusing correlation with causation?

## Data and reproducibility

The source is a deterministic Python generator (seed 20261224), not a real company or customer database. It creates 1,200 fictional subscriptions across six signup cohorts, January–June 2026, with observation through 30 September 2026. Each cohort has 200 subscribers; every subscriber has completed a 90-day observation window.

The generator intentionally gives different simulated cancellation risks by engagement band, plan and acquisition channel. These differences demonstrate the analysis workflow; they are not evidence about actual customers or a validated prediction model.

| Field | Meaning |
| --- | --- |
| customer_id | Fictional unique ID, prefixed DEMO |
| signup_date | Subscription start date |
| plan | Basic, Plus or Premium |
| channel | Organic, Paid ads or Referral |
| first_30d_sessions | Simulated session count in the first 30 days |
| engagement_band | Low (0–3), Medium (4–11), High (12+) |
| churn_date | Observed simulated cancellation date, or blank |
| observation_end | Fixed snapshot date, 30 September 2026 |

## Method

1. Generate and load CSV records, validate unique IDs and observation windows.
2. Define 90-day churn as a cancellation on or before signup + 90 days. Retention = one minus the churn rate.
3. Compare retention by signup month and churn by engagement, subscription plan and marketing channel.
4. Reconcile group totals to the global cancellation and subscriber counts.
5. Recommend measurable experiments rather than claiming causal effects.

Every cancellation in the simulation occurs after day 30, so the first-30-day usage metric is available for every subscriber. In a real system, earlier churn must be modeled separately to avoid selection or survivorship bias. Customers with no observed 90-day cancellation count as retained at that point, even if they canceled later. Missing churn dates mean no observed cancellation before the snapshot, not proof of future retention.

## Results

- **80.6%** retained at day 90 (967/1,200), with 233 customers (19.4%) canceling by day 90.
- Low engagement had **37.2%** 90-day churn (110/296) versus 8.8% (34/388) for high engagement. The gap is 28.4 percentage points.
- Paid ads had 21.2% churn versus 18.0% for referral acquisition. These simulated segment differences do not establish a causal effect from the channel.
- Cohort retention ranged from 78.5% (March) to 82.0% (February).

## Recommendations

Run a randomized onboarding test for low-engagement subscribers, comparing 90-day retention and opt-out rate against control. Investigate onboarding and customer mix across acquisition channels before changing spend. Report cohort and segment sample sizes and uncertainty in actual business reporting.

## Run locally

No third-party packages are needed (Python 3.10+).

```bash
python analysis.py
python -m unittest -v test_analysis.py
```

The first command regenerates `subscriptions.csv` and `summary.json`. The included notebook, `analysis.ipynb`, reproduces the generator and analysis independently in Colab, and includes a simple visualization step using Matplotlib (installed in Colab). For the notebook, use File → Upload notebook and Runtime → Run all.

The web portfolio uses the calculated values from `summary.json`. No real customer records, private business data or production metrics are present.
