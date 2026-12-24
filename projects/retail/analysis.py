"""Reproduce this fictional retail analysis using Python's standard library.
Run: python analysis.py
No real retailer or customer records are used.
"""
from collections import defaultdict
from csv import DictReader, DictWriter
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
import json
import random

ROOT = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
SEED = 20261224
PRODUCTS = {
    "Home & living": [("Linen set", 49900, 26500), ("Table lamp", 39900, 21500),
                      ("Cookware set", 64900, 31500)],
    "Electronics": [("Wireless earbuds", 79900, 49000), ("Power bank", 39900, 24000),
                    ("Bluetooth speaker", 89900, 53000)],
    "Apparel": [("Cotton tee", 19900, 8000), ("Zip hoodie", 54900, 22500),
                ("Denim trousers", 49900, 21500)],
    "Personal care": [("Body care gift set", 28900, 13000), ("Skincare kit", 44900, 21500),
                      ("Fragrance mist", 23900, 11000)],
}
REGIONS = ["Gauteng", "Western Cape", "KwaZulu-Natal", "Eastern Cape"]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
DISCOUNTS = [0, 10, 20, 30]
FIELDS = ["line_id", "sale_date", "region", "category", "product", "quantity",
          "unit_list_price_zar", "unit_cost_zar", "discount_pct", "list_sales_zar",
          "discount_value_zar", "net_sales_zar", "cost_of_goods_zar", "gross_profit_zar"]


def money(cents):
    """Use exact cents internally; convert only at output."""
    return f"{Decimal(cents) / Decimal(100):.2f}"


def cents(value):
    return int(Decimal(value) * 100)


def rand_date(rng, month):
    first = date(2025, month, 1)
    following = date(2026, 1, 1) if month == 12 else date(2025, month + 1, 1)
    return first + timedelta(days=rng.randrange((following - first).days))


def create_dataset(path):
    rng = random.Random(SEED)
    rows = []
    # Deliberate seasonal simulation assumptions, not actual observed conditions.
    counts = [100, 105, 110, 105, 115, 120, 110, 125, 120, 130, 220, 190]
    for month, count in enumerate(counts, 1):
        for _ in range(count):
            region = rng.choices(REGIONS, weights=[43, 24, 20, 13])[0]
            category = rng.choices(list(PRODUCTS), weights=[26, 25, 31, 18])[0]
            product, price, cost = rng.choice(PRODUCTS[category])
            weights = [28, 30, 29, 13] if month == 11 else [48, 30, 16, 6]
            discount = rng.choices(DISCOUNTS, weights=weights)[0]
            qty = rng.choices([1, 2, 3, 4, 5], weights=[60, 25, 9, 4, 2])[0]
            line_price = price * qty
            line_discount = line_price * discount // 100
            revenue = line_price - line_discount
            line_cost = cost * qty
            profit = revenue - line_cost
            rows.append(dict(
                line_id=f"SA-{len(rows)+1:05d}", sale_date=rand_date(rng, month).isoformat(),
                region=region, category=category, product=product, quantity=qty,
                unit_list_price_zar=money(price), unit_cost_zar=money(cost), discount_pct=discount,
                list_sales_zar=money(line_price), discount_value_zar=money(line_discount),
                net_sales_zar=money(revenue), cost_of_goods_zar=money(line_cost),
                gross_profit_zar=money(profit),
            ))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def load_dataset(path):
    with path.open(encoding="utf-8") as handle:
        return list(DictReader(handle))


def calculate(rows):
    """Recompute every financial measure and assert generated data reconciles."""
    assert len(rows) == len({r["line_id"] for r in rows}), "Duplicate transaction line IDs"
    monthly = defaultdict(lambda: [0, 0, 0])
    category = defaultdict(lambda: [0, 0, 0])
    discount = defaultdict(lambda: [0, 0, 0])
    region = defaultdict(lambda: [0, 0, 0])
    totals = [0, 0, 0, 0]  # sales, profit, units, discount
    for r in rows:
        qty = int(r["quantity"])
        pct = int(r["discount_pct"])
        assert 1 <= qty <= 5 and pct in DISCOUNTS
        assert r["region"] in REGIONS and r["category"] in PRODUCTS
        assert date.fromisoformat(r["sale_date"]).year == 2025
        list_sales = cents(r["unit_list_price_zar"]) * qty
        disc = list_sales * pct // 100
        sales = list_sales - disc
        cost = cents(r["unit_cost_zar"]) * qty
        profit = sales - cost
        assert (
            cents(r["list_sales_zar"]), cents(r["discount_value_zar"]),
            cents(r["net_sales_zar"]), cents(r["cost_of_goods_zar"]),
            cents(r["gross_profit_zar"]),
        ) == (list_sales, disc, sales, cost, profit), f"Reconciliation error {r['line_id']}"
        totals = [a+b for a, b in zip(totals, [sales, profit, qty, disc])]
        month = int(r["sale_date"][5:7])
        for target, key in [(monthly, month), (category, r["category"]),
                            (discount, pct), (region, r["region"])]:
            target[key] = [a+b for a, b in zip(target[key], [sales, profit, qty])]
    for group in (monthly, category, discount, region):
        assert [sum(x[i] for x in group.values()) for i in range(3)] == totals[:3]
    return totals, monthly, category, discount, region


def margin(x):
    return 100 * x[1] / x[0] if x[0] else 0


def zar(x):
    return "R" + f"{Decimal(x)/100:,.0f}"


def chart(title, unit, labels, values, kind):
    return {"title": title, "unit": unit, "labels": labels,
            "values": [round(v, 2) for v in values], "type": kind}


def create_summary(rows):
    totals, monthly, categories, discounts, regions = calculate(rows)
    peak = max(monthly, key=lambda k: monthly[k][0])
    best = max(categories, key=lambda k: categories[k][1])
    worst = min(categories, key=lambda k: margin(categories[k]))
    gauteng_share = 100 * regions["Gauteng"][0] / totals[0]
    base_margin = margin(discounts[0])
    deep_margin = margin(discounts[30])
    return {
        "id": "retail",
        "title": "Retail Sales & Profitability",
        "subtitle": "Revenue quality, seasonal demand and discount trade-offs",
        "domain": "Retail & commercial analytics",
        "tools": ["Python", "CSV", "Exploratory data analysis", "KPI reporting"],
        "source": f"Deterministic synthetic South African retail data: {len(rows):,} transaction lines, Jan–Dec 2025. All stores, products and results are fictional.",
        "question": "Which months, categories and discount bands contribute the most sales and gross profit, and where is margin under pressure?",
        "metrics": [
            {"label": "Net sales", "value": zar(totals[0]), "detail": "After line-level discounts; before VAT"},
            {"label": "Gross profit", "value": zar(totals[1]), "detail": "Net sales less product cost"},
            {"label": "Gross margin", "value": f"{margin(totals):.1f}%", "detail": "Gross profit ÷ net sales"},
            {"label": "Units sold", "value": f"{totals[2]:,}", "detail": f"Across {len(rows):,} transaction lines"},
        ],
        "charts": [
            chart("Monthly net sales", "ZAR", MONTHS, [monthly[m][0]/100 for m in range(1,13)], "line"),
            chart("Gross profit by category", "ZAR", list(PRODUCTS), [categories[c][1]/100 for c in PRODUCTS], "bar"),
            chart("Gross margin by discount band", "%", [f"{d}%" for d in DISCOUNTS],
                  [margin(discounts[d]) for d in DISCOUNTS], "bar"),
            chart("Net sales by province", "ZAR", REGIONS, [regions[r][0]/100 for r in REGIONS], "bar"),
        ],
        "findings": [
            f"{MONTHS[peak-1]} led net sales at {zar(monthly[peak][0])}; the simulated line volume was explicitly higher near year-end.",
            f"{best} delivered the largest gross profit ({zar(categories[best][1])}), while {worst} had the lowest category margin ({margin(categories[worst]):.1f}%).",
            f"The 30% discount band earned {deep_margin:.1f}% gross margin versus {base_margin:.1f}% without discounts, a {base_margin-deep_margin:.1f} percentage-point difference. This is descriptive, not a causal promotion effect.",
            f"Gauteng contributed {gauteng_share:.1f}% of simulated net sales.",
        ],
        "recommendations": [
            "Run a weekly category-level profit and margin review rather than judging promotions on revenue alone.",
            f"Investigate the low-margin {worst.lower()} assortment and test discount guardrails against specific unit economics.",
            "Plan stock and staffing around the year-end simulation peaks, then validate with real historical data before using the pattern to forecast.",
            "Use a controlled promotion test with a comparison group to estimate incremental demand, contribution margin and any cannibalisation.",
        ],
        "method": [
            "Generate fictional 2025 line-level transactions using a documented random seed and explicit seasonal assumptions.",
            "Validate unique line IDs, dates, units, discount bands and integer-cent financial identities.",
            "Aggregate net sales and gross profit by month, category, province and discount band; compute weighted margins.",
            "Reconcile all grouped totals to the dataset total. Interpret associations, not causal promotion effects.",
            "Values exclude VAT, overhead, returns and shipping, so gross profit is not net operating profit.",
        ],
        "files": [
            {"label": "Fictional retail CSV", "path": "retail_sales.csv"},
            {"label": "Python analysis", "path": "analysis.py"},
            {"label": "Colab notebook", "path": "retail_analysis.ipynb"},
            {"label": "Project documentation", "path": "README.md"},
        ],
    }


def main():
    dataset = ROOT / "retail_sales.csv"
    create_dataset(dataset)
    rows = load_dataset(dataset)
    summary = create_summary(rows)
    with (ROOT / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    print(f"PASS: {len(rows):,} unique line IDs, financial identities and grouping totals.")
    for metric in summary["metrics"]:
        print(f"{metric['label']}: {metric['value']}")
    for finding in summary["findings"]:
        print("*", finding)
    return summary


if __name__ == "__main__":
    main()
