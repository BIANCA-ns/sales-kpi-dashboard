"""Check the browser dashboard against SQL. Needs Playwright and Chrome, which the other steps do not use.

    pip install playwright && playwright install chromium
    python src/validate_web.py            # or: python src/validate_web.py /path/to/chrome

1. The 13 filter combinations of data/results/reference_kpis.csv, nine values each.
2. The change by salesperson, product category and customer on the Team page, recalculated with DuckDB.
"""
from pathlib import Path
import csv
import sys

import duckdb
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
M = ROOT / "data/model"
KPI = """r => { const D = DATA, ix = (a, v) => v ? a.indexOf(v) : null;
  return kpi({from: monthIndex(r.from_month.slice(0, 7)), to: monthIndex(r.to_month.slice(0, 7)),
              region: ix(D.regions, r.region), manager: ix(D.managers, r.manager), category: ix(D.categories, r.category)}) }"""
MOVERS = """([m, region, col, names]) => { const i = monthIndex(m);
  return movers({from: i, to: i, region: region ? DATA.regions.indexOf(region) : null}, col, DATA[names])
         .map((x, n) => [x.name, x.now, x.prior]) }"""
# month, current window, prior window
WINDOWS = [("2026-11", "2026-11-01", "2026-11-30", "2026-10-01", "2026-10-31"),
           ("2026-12", "2026-12-01", "2026-12-21", "2026-11-01", "2026-11-21"),
           ("2025-06", "2025-06-01", "2025-06-30", "2025-05-01", "2025-05-31")]
DIMS = [("salesperson_name", 6, "salespeople"), ("category", 3, "categories"), ("customer_name", 4, "customers")]


def team_sql(col, region, w):
    return duckdb.sql(f"""
        SELECT {col}, SUM(net_amount) FILTER (date BETWEEN '{w[1]}' AND '{w[2]}'),
                      SUM(net_amount) FILTER (date BETWEEN '{w[3]}' AND '{w[4]}')
        FROM '{M}/fact_sales.csv' JOIN '{M}/dim_salesperson.csv' USING (salesperson_key)
        JOIN '{M}/dim_product.csv' USING (product_key) JOIN '{M}/dim_customer.csv' USING (customer_key)
        JOIN '{M}/dim_region.csv' r ON r.region_key = fact_sales.region_key
        WHERE is_valid_sale = 1 AND (date BETWEEN '{w[1]}' AND '{w[2]}' OR date BETWEEN '{w[3]}' AND '{w[4]}')
          {f"AND r.region_name = '{region}'" if region else ""}
        GROUP BY 1""").fetchall()


with sync_playwright() as p:
    page = p.chromium.launch(executable_path=sys.argv[1] if len(sys.argv) > 1 else None, args=["--no-sandbox"]).new_page()
    page.goto((ROOT.parent / "web/index.html").as_uri(), wait_until="load")

    checked = wrong = 0
    for r in csv.DictReader(open(ROOT / "data/results/reference_kpis.csv")):
        for k, v in page.evaluate(KPI, r).items():
            tol = 1e-6 if "attain" in k or "change" in k else 0.011
            same = (r[k] == "" and v is None) or (r[k] != "" and v is not None and abs(float(r[k]) - v) <= tol)
            checked, wrong = checked + 1, wrong + (not same)
            if not same:
                print("different:", r["scenario"], k, v, r[k])
    print(f"KPI values:  {checked - wrong} of {checked} equal")

    team = bad = 0
    for w in WINDOWS:
        for region in (None, "North", "South", "West"):
            for col, index, names in DIMS:
                sql = {n: (a or 0, b or 0) for n, a, b in team_sql(col, region, w)}
                web = {n: (a, b) for n, a, b in page.evaluate(MOVERS, [w[0], region, index, names])}
                for n in sql.keys() | web.keys():
                    same = n in sql and n in web and all(abs(x - y) < 0.011 for x, y in zip(sql[n], web[n]))
                    team, bad = team + 1, bad + (not same)
                    if not same:
                        print("different:", w[0], region, n, web.get(n), sql.get(n))
    print(f"Team rows:   {team - bad} of {team} equal")
sys.exit(bool(wrong or bad))
