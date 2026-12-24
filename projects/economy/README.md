# South Africa: Economy in Focus

**Portfolio case study | South Africa | 2015–2025**

## Business question

How did GDP growth, consumer inflation and unemployment evolve over the same period? This case study explores publicly available, nationally aggregated annual indicators to develop a small reproducible macroeconomic report.

## Data provenance and licence

**Real public data.** Retrieved 24 December 2026 from the World Bank Indicators API, country ZAF, covering the 11 full calendar years 2015–2025. The source snapshot reports a dataset update date of 16 December 2026. Initial and revised WDI estimates may differ; results refer to the archived API extract, not claims about a current quarter or a later revision. The three indicator pages identify the data as CC BY 4.0.

| CSV column | Official indicator | Original data providers |
|---|---|---|
| `gdp_growth_pct` | [NY.GDP.MKTP.KD.ZG: GDP growth (annual %)](https://data.worldbank.org/indicator/NY.GDP.MKTP.KD.ZG?locations=ZA) | National statistics/central banks, OECD national accounts, World Bank estimates |
| `cpi_inflation_pct` | [FP.CPI.TOTL.ZG: Inflation, consumer prices (annual %)](https://data.worldbank.org/indicator/FP.CPI.TOTL.ZG?locations=ZA) | IMF International Financial Statistics |
| `unemployment_pct` | [SL.UEM.TOTL.ZS: Unemployment, total (% of total labor force), modeled ILO estimate](https://data.worldbank.org/indicator/SL.UEM.TOTL.ZS?locations=ZA) | International Labour Organization, ILO Modelled Estimates (ILOEST), ILOSTAT |

**Attribution:** The World Bank: World Development Indicators: national statistics, OECD, World Bank, IMF International Financial Statistics, and International Labour Organization (ILO Modelled Estimates), as detailed above. [World Bank data terms](https://data.worldbank.org/summary-terms-of-use), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [ILO modelled estimates methodology](https://ilostat.ilo.org/databases/iloest/description/).

[GDP API response](https://api.worldbank.org/v2/country/ZAF/indicator/NY.GDP.MKTP.KD.ZG?date=2015:2025&format=json&per_page=100) · [CPI API response](https://api.worldbank.org/v2/country/ZAF/indicator/FP.CPI.TOTL.ZG?date=2015:2025&format=json&per_page=100) · [Unemployment API response](https://api.worldbank.org/v2/country/ZAF/indicator/SL.UEM.TOTL.ZS?date=2015:2025&format=json&per_page=100).

## Method

1. Extract and archive original API JSON responses in `raw/`.
2. Verify each response has the correct indicator, country and 11 unique years with no missing or invalid values.
3. Join by year and save the unrounded observations to `south_africa_indicators.csv`.
4. Compute 2025 values, maxima, minima and differences in percentage points.
5. Render independent trend lines and write the dashboard data to `summary.json`.

## Reproduce

From this directory, with Python 3.9 or newer:

```bash
python analysis.py
```

No third-party dependencies. The script reproduces results offline from archived JSON. To deliberately refresh the source vintage: `python analysis.py --refresh`. The result may differ if WDI revises its estimates.

The `analysis.ipynb` notebook can be run in Google Colab: upload the notebook plus the supplied CSV when prompted. It uses pandas and Matplotlib for independent tabular summaries and charts.

## Interpretation and limitations

- GDP growth measures the annual change in real output, not GDP per capita.
- Inflation represents annual consumer price growth; lower inflation does not necessarily mean prices fell.
- Unemployment is a modeled ILO estimate as a share of the labour force, not the official quarterly national survey rate. The aggregate is not split by age, sex or province.
- Time-series movement is descriptive; no causal effect, forecast, investment recommendation or policy efficacy claim is made.
- The dataset has only 11 annual observations per indicator, insufficient for robust modeling of structural relationships.

## Deliverables

- `analysis.py` — deterministic extraction validation and descriptive analysis
- `south_africa_indicators.csv` — joined annual indicators
- `analysis.ipynb` — runnable Colab notebook
- `raw/` — three archived source responses
- `summary.json` — computed dashboard-ready metrics and chart arrays

