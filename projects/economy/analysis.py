"""Reproduce the South Africa WDI portfolio analysis from archived API responses."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import json
import math
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
YEARS = list(range(2015, 2026))
SERIES = {
    "gdp": ("NY.GDP.MKTP.KD.ZG", "gdp_growth_pct"),
    "inflation": ("FP.CPI.TOTL.ZG", "cpi_inflation_pct"),
    "unemployment": ("SL.UEM.TOTL.ZS", "unemployment_pct"),
}

def api_url(code):
    return (
        f"https://api.worldbank.org/v2/country/ZAF/indicator/{code}"
        "?date=2015:2025&format=json&per_page=100"
    )

def read_data(refresh=False):
    """Validate country, indicator, year coverage, numeric values and duplicates."""
    records = {year: {"year": year} for year in YEARS}
    updates = {}
    for key, (code, column) in SERIES.items():
        path = BASE / "raw" / f"{key}.json"
        if refresh:
            with urlopen(api_url(code), timeout=30) as response:
                data = json.load(response)
            path.parent.mkdir(exist_ok=True)
        else:
            data = json.loads(path.read_text(encoding="utf-8"))
        metadata, rows = data
        assert metadata["pages"] == 1
        assert metadata["total"] == len(YEARS)
        seen = set()
        for row in rows:
            y, value = int(row["date"]), row["value"]
            assert row["countryiso3code"] == "ZAF" and row["indicator"]["id"] == code
            assert y in YEARS and y not in seen
            assert value is not None and math.isfinite(float(value))
            if key == "unemployment":
                assert 0 <= value <= 100
            assert value > -100, "Rate out of expected bounds"
            seen.add(y)
            records[y][column] = float(value)
        assert seen == set(YEARS)
        updates[key] = metadata.get("lastupdated", "not provided")
        if refresh:
            path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return list(records.values()), updates

def build_summary(rows, updates):
    first, latest = rows[0], rows[-1]
    by_year = {r["year"]: r for r in rows}
    trough = min(rows, key=lambda r: r["gdp_growth_pct"])
    rebound = max(rows, key=lambda r: r["gdp_growth_pct"])
    peak_cpi = max(rows, key=lambda r: r["cpi_inflation_pct"])
    peak_unemp = max(rows, key=lambda r: r["unemployment_pct"])
    increase = latest["unemployment_pct"] - first["unemployment_pct"]
    percent = lambda n: f"{n:.2f}%"
    points = lambda n: f"{n:+.2f} pp"
    latest_year = latest["year"]

    charts = [{
        "title": title, "unit": "%", "labels": [str(r["year"]) for r in rows],
        "values": [round(r[column], 4) for r in rows], "type": "line"
    } for title, column in [
        ("Real GDP growth (annual %)", "gdp_growth_pct"),
        ("Consumer price inflation (annual %)", "cpi_inflation_pct"),
        ("Unemployment (modeled ILO estimate)", "unemployment_pct"),
    ]]

    return {
        "id": "economy",
        "title": "South Africa: Economy in Focus",
        "subtitle": "Macroeconomic trends, 2015–2025",
        "domain": "Economic data",
        "tools": ["Python", "World Bank API", "CSV", "Data visualization"],
        "source": "Real World Bank World Development Indicators; GDP: national accounts/OECD/World Bank; CPI: IMF International Financial Statistics; unemployment: ILOEST. CC BY 4.0. Annual observations from an archived API extract (24 Dec 2026); values are subject to revision.",
        "question": "How did South Africa's real GDP growth, consumer inflation and unemployment evolve between 2015 and 2025?",
        "metrics": [
            {
                "label": f"{latest_year} GDP growth", "value": percent(latest["gdp_growth_pct"]),
                "detail": f"Real annual rate; {percent(by_year[2024]['gdp_growth_pct'])} in 2024",
            },
            {
                "label": f"{latest_year} inflation", "value": percent(latest["cpi_inflation_pct"]),
                "detail": f"Annual CPI inflation; {points(latest['cpi_inflation_pct'] - peak_cpi['cpi_inflation_pct'])} from the {peak_cpi['year']} peak",
            },
            {
                "label": f"{latest_year} unemployment", "value": percent(latest["unemployment_pct"]),
                "detail": f"Modeled ILO estimate; {points(increase)} since 2015",
            },
        ],
        "charts": charts,
        "findings": [
            f"Real GDP growth reached its period low of {percent(trough['gdp_growth_pct'])} in {trough['year']}, followed by {percent(rebound['gdp_growth_pct'])} in {rebound['year']}; growth in 2025 was {percent(latest['gdp_growth_pct'])}.",
            f"Annual consumer inflation peaked at {percent(peak_cpi['cpi_inflation_pct'])} in {peak_cpi['year']} and eased to {percent(latest['cpi_inflation_pct'])} by 2025. A decline in inflation indicates slower price increases, not necessarily falling prices.",
            f"The modeled unemployment rate was {percent(first['unemployment_pct'])} in 2015, reached {percent(peak_unemp['unemployment_pct'])} in {peak_unemp['year']}, and was {percent(latest['unemployment_pct'])} in 2025, a {points(increase)} change over the full period.",
        ],
        "recommendations": [
            "Track all three indicators together; no single series measures overall economic wellbeing.",
            "For a deeper labour-market analysis, compare age, province and sex disaggregations from Statistics South Africa. Do not substitute the ILO modeled estimate for the official quarterly survey rate.",
            "Refresh the extract when WDI releases revisions and compare vintages before interpreting year-to-year changes.",
        ],
        "method": [
            "Extract three indicator series from the World Bank API for South Africa (ZAF), 2015–2025 inclusive.",
            "Preserve original JSON snapshots; validate indicator and country codes, year coverage, uniqueness and finite values.",
            "Join the three indicators by year into a tidy CSV; compute latest values, peaks, troughs and percentage-point changes.",
            "Review descriptive trends in separate annual-percent charts; no causal conclusions or forecasts are made.",
            f"Coverage: {len(rows)} annual rows, {3 * len(rows)} observations, no missing values. December 2026 extract; API lastupdated metadata: {', '.join(f'{k} {v}' for k, v in updates.items())}.",
        ],
        "files": [
            {"label": "Complete source and data (ZIP)", "path": "economy-project.zip"},
            {"label": "Clean dataset (CSV)", "path": "south_africa_indicators.csv"},
            {"label": "Reproducible Python analysis", "path": "analysis.py"},
            {"label": "Sources, definitions and methodology", "path": "README.md"},
            {"label": "Runnable analysis notebook", "path": "analysis.ipynb"},
        ],
    }

def main():
    parser = ArgumentParser()
    parser.add_argument("--refresh", action="store_true", help="Re-fetch latest WDI vintage; values may change")
    args = parser.parse_args()
    rows, updates = read_data(args.refresh)
    with (BASE / "south_africa_indicators.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["year", *(i[1] for i in SERIES.values())])
        writer.writeheader()
        writer.writerows(rows)
    summary = build_summary(rows, updates)
    for chart in summary["charts"]:
        assert len(chart["labels"]) == len(chart["values"]) == len(YEARS)
    (BASE / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"PASS: {len(rows)} years, {3 * len(rows)} observations, no missing years/values.")
    print("2025: " + "; ".join(f"{m['label']}: {m['value']}" for m in summary["metrics"]))

if __name__ == "__main__":
    main()
