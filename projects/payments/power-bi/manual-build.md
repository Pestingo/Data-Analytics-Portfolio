# Manual Power BI build
1. Import payment_attempts.csv as a table named Payments. In Power Query change column types and rename as follows:

| CSV source | Model name | Data type |
| --- | --- | --- |
| attempt_id | Attempt ID | Text |
| attempt_date | Attempt Date | Date |
| channel | Channel | Text |
| payment_type | Payment Type | Text |
| amount_zar_cents | Amount ZAR Cents | Whole number |
| status | Status | Text |
| response_ms | Response ms | Whole number |
| failure_reason | Failure Reason | Text |
| ledger_check | Ledger Check | Text |

Add a custom Power Query column named Month using `Date.ToText([Attempt Date], "yyyy-MM", "en-US")` (text). Close & Apply.
2. In Report View select the Payments table, create the measures from measures.dax one at a time with Modeling → New measure. Set Success Rate, Failure Rate, Latency Breach Rate and Ledger Mismatch Rate formats to Percentage (2 decimal places).
3. Build a 1280 × 800 canvas. Header text: Payment Operations | Quality & Reliability; subtitle: Independent synthetic data case study · Designed by Pester Mbhetse.
4. Place three dropdown slicers in a row: Month, Channel, Payment Type.
5. Add five cards: Payment Attempts; Success Rate; Failure Rate; Latency Breach Rate; Ledger Mismatches.
6. Use a line chart for Month vs Failure Rate, clustered bar for Channel vs Failure Rate, clustered column for Channel vs Latency Breach Rate, and clustered bar for Failure Reason vs Failed Attempts. Sort Month ascending and the channel bar by Failure Rate descending. Exclude blank Failure Reason if it appears.
7. Select the Report theme, browse to PaymentsQA.theme.json, and import it. Use design_preview.png as a layout reference, not as a Power BI screenshot.
8. Check the expected values in README.md, test slicers, and save your report.
