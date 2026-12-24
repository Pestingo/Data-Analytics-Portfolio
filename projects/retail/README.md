# Retail Sales & Profitability

**Portfolio project • Python • Commercial analytics • South Africa**

## Decision problem

A fictional retail chain wants to understand revenue quality across four South African provinces. Which months and merchandise categories contribute gross profit, and where is margin under pressure? The emphasis is on calculating dependable measures, comparing sales with profitability, and translating patterns into business decisions.

> **Synthetic data only.** This is a learning project, not evidence about actual retail performance. All 1,550 transaction lines and 12 months of data were generated locally with a fixed seed. No merchant, customer, or employer data is included.

## Results from the simulated dataset

| Metric | Result |
|---|---:|
| Net sales (excluding VAT) | R1,131,190 |
| Gross profit | R497,725 |
| Gross margin | 44.0% |
| Units sold | 2,526 |

- November leads net sales at R161,738. Higher year-end transaction volume is an explicit assumption in the generator, not evidence of a real seasonal trend.
- Apparel produces the largest gross profit (R184,688). Electronics has the lowest category margin (33.5%).
- The 30% discount band earns 28.1% margin versus 49.4% at no discount (21.4 percentage points using unrounded margins). This does **not** prove the promotion causes lower total profit or demand.
- Gauteng represents 44.4% of net sales in this sample.

## Reproduce the analysis

Python 3.10+; the script has no third-party dependencies.

```bash
python analysis.py
```

The script regenerates `retail_sales.csv` and `summary.json`, recomputes every line's net sales and gross profit using integer cents, and checks that all group totals match the total. It was executed twice and both CSV and JSON SHA-256 hashes were identical. Do not run with Python's optimisation flag (`-O`), which disables assertions.

Alternatively, download `retail_analysis.ipynb`, upload to Google Colab, and run the cells from top to bottom. The notebook is self-contained and generates the same dataset. Its chart cell uses Matplotlib (available in Colab). Every notebook code cell was executed in a clean local Python environment, and the generated CSV and JSON were byte-identical to the script outputs. The live Colab interface was not opened during testing.

## Data dictionary

| Field | Meaning |
|---|---|
| line_id | Unique synthetic transaction line |
| sale_date | Simulated 2025 date, YYYY-MM-DD |
| region | Province: Gauteng, Western Cape, KwaZulu-Natal or Eastern Cape |
| category | Merchandise category |
| product | Fictional product |
| quantity | Units in that line |
| unit_list_price_zar | Unit selling price before discount, excluding VAT |
| unit_cost_zar | Simulated unit cost of goods |
| discount_pct | 0%, 10%, 20% or 30% discount |
| list_sales_zar | Quantity × original unit price |
| discount_value_zar | List sales × discount rate |
| net_sales_zar | List sales less discount |
| cost_of_goods_zar | Quantity × unit cost |
| gross_profit_zar | Net sales less cost of goods |

Gross margin is **total gross profit ÷ total net sales**, not the average of row-level percentages. Each transaction line has unique ID and a single product. The generator fixes the number of lines per month and uses weighted simulated province, category, quantity and discount distributions. The November discount mix is different by design.

## Recommendations and limits

- Track gross margin as well as revenue with category-level reporting.
- Review electronics unit economics and run controlled promotion tests to understand incremental demand.
- Validate seasonal observations and stock plans against real transaction histories before implementing decisions.

The data excludes actual historical sales, consumer behaviour, VAT, returns, overhead, shipping and inventory constraints. Gross profit is not net profit. The analysis demonstrates a reproducible workflow, not causal evidence or a production forecast.

## Files

- `analysis.py` – dataset generation, calculated measures, reconciliation checks and dashboard export.
- `retail_sales.csv` – synthetic dataset.
- `summary.json` – chart series, computed KPIs and accompanying interpretation.
- `retail_analysis.ipynb` – runnable Python notebook for Google Colab, including charts.
