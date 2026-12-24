# Data Analytics Portfolio

**Pester Mbhetse | SQL, Python, Data Quality & Business Intelligence**

Five case studies, each built around a practical business question. The focus is not just on dashboards, but on defining metrics, validating the data, reproducing the calculations and explaining what the results mean.

## Selected work

| Case study | Focus | Data & key result |
|---|---|---|
| [01 · Payment Operations & QA Analytics](projects/payments/) | SQL, reconciliation, root-cause investigation | 4,800 synthetic attempts; 93.46% success, 17 ledger mismatches |
| [02 · Retail Sales & Profitability](projects/retail/) | Revenue, gross profit, segmentation | 1,550 synthetic lines; R1.13m net sales, 44.0% gross margin |
| [03 · Subscription Customer Retention](projects/retention/) | Cohorts, churn, engagement | 1,200 synthetic subscriptions; 80.6% 90-day retention |
| [04 · Clinic Appointments & Capacity](projects/appointments/) | Operational KPIs, lead times, reminders | 1,800 synthetic appointments; 17.4% no-show rate among eligible bookings |
| [05 · South Africa: Economy in Focus](projects/economy/) | Public-data ingestion, time series, provenance | World Bank WDI annual GDP growth, inflation and modeled ILO unemployment, 2015–2025 |

Each project includes its business question, data dictionary, reproducible Python code, a Colab-ready notebook, the source dataset, results and limitations. The original source data for the economic case is archived alongside the derived CSV. The first four projects are entirely synthetic learning demonstrations; they do not represent actual customers, patients, banks or employers.

## Payments QA: Power BI

[Native Power BI project files](projects/payments/power-bi/) augment the SQL and Python analysis with report and semantic-model definitions, 12 DAX measures, three slicers and a validation checklist.

![Payments QA dashboard design preview](projects/payments/power-bi/design_preview.png)

*Design preview calculated from the synthetic fixture, not a screenshot from Power BI Desktop. The native PBIP source has been checked offline; opening, refreshing and rendering it in Windows Power BI Desktop is still to be verified.*

## Run the interactive portfolio locally

No JavaScript build step, API credentials or databases are required.

```bash
git clone https://github.com/Pestingo/Data-Analytics-Portfolio.git
cd Data-Analytics-Portfolio
python -m http.server 8000
```

Open http://localhost:8000 in a browser. Explore all five studies, switch between charts and tables, and download the individual project files.

### Reproduce the analysis

Use Python 3.10+ for the scripts; see each project's README for its exact commands, checks and notebook setup. The core Python scripts require only the standard library. The notebooks use Matplotlib and, for the economics study, pandas. Each synthetic dataset uses deterministic generation; no credentials or private datasets are needed.

## Data and responsible interpretation

- All bank, retail, clinic and subscription records are fictional. Reported associations are not causal evidence or real client outcomes.
- The World Bank data is credited in the [economics case study](projects/economy/README.md), including the indicator definitions, source links, retrieval date and CC BY 4.0 attribution. The unemployment series is a modeled ILO estimate, not the Stats SA quarterly unemployment series.
- The earlier [South Africa Trends Analysis Dashboard](https://github.com/Pestingo/South-African-Trends-Analysis-Dashboard) was a visualization prototype. This new study emphasizes archived source inputs, reproducible calculations and explicit definitions.

**Designed by Pester Mbhetse.** Independent portfolio learning projects, developed with AI-assisted implementation and documented verification.
