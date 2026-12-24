# Payments QA | Power BI project

**Designed by Pester Mbhetse** · Independent portfolio learning project

## Open the report on Windows

1. Extract the complete ZIP into a short local folder (for example C:\\Portfolio\\PaymentsQA). Keep the two project folders next to `PaymentsQA.pbip`.
2. Open `PaymentsQA.pbip` in an up-to-date Power BI Desktop installation.
3. Select **Home → Refresh** to import the embedded synthetic CSV. There are no server credentials or external data connections. If Desktop displays a Power Query confirmation, inspect the query; it decodes the included CSV and converts fields to the specified types.
4. Optional: select **View → Themes → Browse for themes** and choose `PaymentsQA.theme.json`.
5. Ensure all three slicers are cleared, then compare the KPI cards to the validation checklist below. Select the API channel and May 2026 to explore the simulated incident.
6. Use **File → Save as** and save as `PaymentsQA.pbix` if desired, or retain the PBIP structure for source control.

The native PBIP report and semantic-model definitions are supplied. This package was authored offline; the report must be opened, refreshed and visually checked in Power BI Desktop before claiming a successful native report run. It is not an already-processed PBIX file, and `design_preview.png` is an independently generated design preview, not a Power BI screenshot.

## Business question

Which channels and months have higher payment failures, latency breaches and reconciliation exceptions in a fictional payment operation? What would a QA analyst investigate?

## Dataset

4,800 fictional payment attempts dated January–June 2026. Every record is synthetic, generated for practice. There are no African Bank or other employer/customer records. One row equals one attempt, not one unique customer or unique real-world transaction. Amounts are integer ZAR cents. The model stores the same CSV inside a Power Query M expression, so its initial refresh does not depend on a file path. Blank failure reasons are expected for non-failed rows. Pending is neither successful nor failed. Latency breach means >2,000 ms. A ledger mismatch is counted only for a successful attempt.

## Model

One imported **Payments** table; Month is a yyyy-MM column derived from the attempt date. The report uses 12 explicit DAX measures, three dropdown slicers, five KPI cards and four native charts. Measures respond to the report's filter context.

For the full unfiltered dataset:

| KPI | Expected |
| --- | ---: |
| Payment attempts | 4,800 |
| Successful attempts | 4,486 |
| Failed attempts | 233 |
| Pending attempts | 81 |
| Success rate | 93.46% |
| Failure rate | 4.85% |
| Response-time breaches | 176 |
| Latency breach rate | 3.67% |
| Ledger mismatches | 17 |
| Ledger mismatch rate (successful denominator) | 0.38% |

## What to explore

- Compare the failure rate across channels; the API has the highest simulated failure rate.
- Select API and May to identify the injected incident pattern; this is an illustration, not a real bank finding.
- Filter by payment type. Explain why rates, not raw totals, are better for comparing channels of different size.
- Clear the filters and validate the headline counts again.
- As a stretch exercise add a detail page with attempt ID, date, status, response time and ledger check. Add a conditional flag for responses above two seconds.

## If your Power BI version cannot open the PBIP

Use the included `payment_attempts.csv`: **Home → Get data → Text/CSV**; choose Transform Data, rename the query to **Payments**, apply the field names/types in `manual-build.md`, then add the DAX measures from `measures.dax`. Import the included theme and arrange the visuals using the layout reference. This reproduces the analysis without relying on a particular project-file version.

## Resources

- [Microsoft Power BI project files](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview)
- [Microsoft PBIR format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report)
- [Import a custom theme](https://learn.microsoft.com/en-us/power-bi/create-reports/report-themes-create-custom)

`build_project.py` regenerates the model definition and report metadata; `validate_project.py` checks JSON schemas, field references, positions and independent Python data results. The validator needs Python's jsonschema package and network access to official Microsoft schemas. Power BI runtime rendering is a separate check.
