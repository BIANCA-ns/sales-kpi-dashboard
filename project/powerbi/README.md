# Power BI project

Open `SalesKPI.pbip` in Power BI Desktop for Windows. The model is stored as TMDL and the report as PBIR, so every change can be reviewed in Git.

> Tested in Power BI Desktop on December 22 and 23, 2026: the project opens, the data loads, and 514 DAX results match the SQL. That is 8 KPI measures in 13 filter combinations (104 values) plus 410 values behind the charts, colors and notes. With the `Test - West only` role, all three pages showed only the West region. The role was checked before the final page design and has not changed since.

## The three pages

| Page | Question it answers |
|---|---|
| Overview | Did we hit the target, where is the gap, and when did it start? |
| Team and customers | Who, which products and which customers explain the change? |
| Data trust | Does the dashboard match Finance, and what was wrong in the source? |

Hover over a chart for details. In Power BI Desktop, hold **Ctrl** and click the sidebar icons to change pages. Colors and symbols are explained in [docs/metric_dictionary.md](../docs/metric_dictionary.md).

## Open it

1. Download the whole project folder and keep its structure.
2. Open `powerbi/SalesKPI.pbip`.
3. Go to **Home > Transform data > Edit parameters** and set `DataFolder` to the full path of the `data` folder, with no slash at the end. Example: `C:\Portfolio\02-sales-kpi-dashboard\project\data`.
4. Select **OK**, then **Apply changes** or **Refresh**.

## Check the DAX against the SQL

Set the slicers on the Overview page and compare. More combinations are in `data/results/reference_kpis.csv`.

| Month | Other filter | Net revenue | Target | Attainment | Change vs. prior | Active customers |
|---|---|---:|---:|---:|---:|---:|
| Nov 2026 | none | $900,000 | $1,000,000 | 90.0% | -4.7% | 120 |
| Nov 2026 | Region: North | $270,000 | $300,000 | 90.0% | -6.5% | 35 |
| Nov 2026 | Category: Power Tools | $151,327 | $1,000,000 | blank | -5.8% | 71 |
| Dec 2026 | none | $608,109 | $985,000 | 61.7% | -10.9% | 96 |
| Jul, Aug, Sep 2026 | none | $2,843,594 | $2,890,000 | 98.4% | -2.5% | 181 |

To test security, use **Modeling > View as > Test - West only**. Only West should appear.
