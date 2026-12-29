"""Run the SQL files in order and export the star schema and the result tables as CSV.

Run:  python src/run_pipeline.py
"""
from pathlib import Path
import os

import duckdb

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)  # the SQL files use paths relative to the project folder

# Filter combinations used to test every implementation of the KPIs (SQL, pandas, web dashboard, DAX by hand)
SCENARIOS = [  # name, from, to, region, manager, category
    ("Month A, all regions", "2026-11-01", "2026-11-01", None, None, None),
    ("Month A, North", "2026-11-01", "2026-11-01", "North", None, None),
    ("Month A, South", "2026-11-01", "2026-11-01", "South", None, None),
    ("Month A, West", "2026-11-01", "2026-11-01", "West", None, None),
    ("Quarter, all regions", "2026-07-01", "2026-09-01", None, None, None),
    ("Quarter, West", "2026-07-01", "2026-09-01", "West", None, None),
    ("Year to date closed months", "2026-01-01", "2026-11-01", None, None, None),
    ("Month to date, all regions", "2026-12-01", "2026-12-01", None, None, None),
    ("Month to date, West", "2026-12-01", "2026-12-01", "West", None, None),
    ("Closed + partial month", "2026-11-01", "2026-12-01", None, None, None),
    ("Month A, one category", "2026-11-01", "2026-11-01", None, None, "Power Tools"),
    ("Month A, one manager", "2026-11-01", "2026-11-01", None, "Sam Okonkwo", None),
    ("First month, no prior period", "2025-01-01", "2025-01-01", None, None, None),
]


def main():
    con = duckdb.connect()
    for f in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(f.read_text())
        print("ran", f.name)

    (ROOT / "data/model").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/results").mkdir(parents=True, exist_ok=True)
    for t in ["dim_date", "dim_region", "dim_salesperson", "dim_product", "dim_customer",
              "fact_sales", "fact_targets", "fact_finance", "load_info", "user_region_access"]:
        con.execute(f"COPY model.{t} TO 'data/model/{t}.csv' (HEADER)")
    for t in ["quality_log", "reconciliation", "spreadsheet_bridge", "modeling_traps", "alerts", "west_diagnosis"]:
        con.execute(f"COPY results.{t} TO 'data/results/{t}.csv' (HEADER)")
    con.execute("COPY model.region_month TO 'data/results/region_month.csv' (HEADER)")

    con.execute("CREATE TABLE scenarios(scenario TEXT, from_month DATE, to_month DATE, region TEXT, manager TEXT, category TEXT)")
    con.executemany("INSERT INTO scenarios VALUES (?,?,?,?,?,?)", SCENARIOS)
    rows = []
    for s in SCENARIOS:
        cur = con.execute("SELECT * FROM model.kpi(?::DATE, ?::DATE, ?::TEXT, ?::TEXT, ?::TEXT)", s[1:])
        cols = [d[0] for d in cur.description]
        rows.append(cur.fetchone())
    con.execute("CREATE TABLE k AS SELECT 0 AS i, * FROM model.kpi(DATE '2026-11-01', DATE '2026-11-01', NULL, NULL, NULL) LIMIT 0")
    con.executemany(f"INSERT INTO k VALUES ({','.join('?' * (len(cols) + 1))})", [(i, *r) for i, r in enumerate(rows)])
    con.execute("""COPY (SELECT s.* EXCLUDE (i), k.* EXCLUDE (i) FROM (SELECT *, row_number() OVER () - 1 AS i FROM scenarios) s
                   JOIN k USING (i) ORDER BY i) TO 'data/results/reference_kpis.csv' (HEADER)""")

    print("\nMonth A (November 2026)")
    print(con.sql("SELECT region_name, net_revenue, target_amount, round(attainment*100,1) AS pct, gap "
                  "FROM model.region_month WHERE month_start='2026-11-01'"))
    print(con.sql("SELECT * FROM results.alerts"))
    print(con.sql("SELECT * FROM results.west_diagnosis"))


if __name__ == "__main__":
    main()
