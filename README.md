# Which sales number is right?

A sales KPI dashboard for **Horizon Ridge Equipment**, a fictional US distributor with three regional teams. Built with **Power BI and SQL (DuckDB)**, with Python for data generation and validation. All data is synthetic.

**[Open the interactive dashboard](https://bianca-ns.github.io/sales-kpi-dashboard/web/)** (runs in the browser, no Power BI needed)

[![Overview page of the sales dashboard, November 2026](project/images/web-1-overview.png)](https://bianca-ns.github.io/sales-kpi-dashboard/web/)

**Question.** Each region kept its own spreadsheet, and the numbers never agreed. Did the company hit its November target, and which region is behind?

**Answer.** No. Official net revenue was $900,000, or 90% of the $1,000,000 target. The three spreadsheets added up to $1,011,934, which looked like 101%. West is $80,000 below target, and its drop sits in the accounts of two sales reps who left.

**Recommendation.** Assign an owner to every account of those two reps this week, and replace the three spreadsheets with this dashboard. The timing links the drop to the departures but does not prove the cause.

## Where to look

| If you have | Open |
|---|---|
| 1 minute | [One-page summary (PDF)](project/docs/executive_summary.pdf) |
| 5 minutes | [Full write-up: scope, metrics, validation, limits](project/README.md) |
| 10 minutes | [Metric definitions](project/docs/metric_dictionary.md) and [data model](project/docs/data_model.md) |
| Power BI Desktop | [How to open the Power BI project](project/powerbi/README.md) |
| Time for the code | [SQL queries](project/sql) and [DAX measures](project/powerbi/SalesKPI.SemanticModel/definition/tables/_Measures.tmdl) |

## Can the numbers be trusted?

- 130 of 130 KPI checks match an independent calculation in pandas.
- All 514 Power BI results compared with the SQL match.
- 67 of 69 closed region-months match the finance ledger within $1. The other two are open items that offset each other.

## Folders

- `project/` has the analysis: SQL, Power BI, Python, data, documents and images.
- `web/` has the source of the [interactive dashboard](https://bianca-ns.github.io/sales-kpi-dashboard/web/).

To rebuild everything, run the commands in [Run it](project/README.md#run-it) from inside `project/`.
