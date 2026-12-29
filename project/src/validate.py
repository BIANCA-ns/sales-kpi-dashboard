"""Independent check: recompute the KPIs from the raw files with pandas and compare with the SQL results.

Nothing here reads the SQL code or the star schema, so a mistake in the SQL logic would show up as a difference.
Exit code 1 if any required check fails.

Run:  python src/validate.py   (after run_pipeline.py)
"""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, RES = ROOT / "data/raw", ROOT / "data/results"
checks = []


def check(name, got, expected, tol=0.01):
    both_blank = pd.isna(got) and pd.isna(expected)
    ok = both_blank or (not pd.isna(got) and not pd.isna(expected) and abs(float(got) - float(expected)) <= tol)
    checks.append((name, got, expected, "PASS" if ok else "FAIL"))


# ---- rebuild clean sales from the raw export
s = pd.read_csv(RAW / "sales.csv", dtype=str, keep_default_na=False)
s["date"] = pd.to_datetime(s.sale_date, format="mixed", dayfirst=False)
s["status"] = s.status.str.strip().str.capitalize()
s["net"] = pd.to_numeric(s.net_amount, errors="coerce")
s = s.sort_values("exported_at").drop_duplicates("sale_id", keep="last")
s = s[(s.status == "Completed") & s.net.notna()]
s["month"] = s.date.dt.to_period("M")

people = pd.read_csv(RAW / "people.csv", parse_dates=["active_from"]).sort_values("active_from")
s = pd.merge_asof(s.sort_values("date"), people, left_on="date", right_on="active_from", by="salesperson_id")
s = s.merge(pd.read_csv(RAW / "regions.csv"), on="region_id")
s = s.merge(pd.read_csv(RAW / "products.csv")[["product_id", "category"]], on="product_id", how="left")
targets = pd.read_csv(RAW / "targets.csv").merge(pd.read_csv(RAW / "regions.csv"), on="region_id")
targets["month"] = pd.PeriodIndex(targets.month, freq="M")
holidays = [np.datetime64(d, "D") for d in pd.read_csv(RAW / "us_federal_holidays.csv").date]
through = pd.Timestamp("2026-12-21")
FIRST = pd.Period("2025-01", "M")


def kpis(m1, m2, region, manager, category):
    m1, m2 = pd.Period(m1, "M"), pd.Period(m2, "M")
    n = (m2 - m1).n + 1
    f, t = s, targets[(targets.month >= m1) & (targets.month <= m2)]
    if isinstance(region, str):
        f, t = f[f.region_name == region], t[t.region_name == region]
    if isinstance(manager, str):
        f = f[f.manager_name == manager]
    if isinstance(category, str):
        f = f[f.category == category]
    cur = f[(f.month >= m1) & (f.month <= m2)]
    prv = f[(f.month >= m1 - n) & (f.month <= m2 - n)]
    if m2 == through.to_period("M"):                       # partial month: same day-of-month cut
        prv = prv[~((prv.month == m2 - n) & (prv.date.dt.day > through.day))]

    def share(m):
        a, z = m.start_time.date(), (m + 1).start_time.date()
        cut = min((through + pd.Timedelta(days=1)).date(), z)
        return np.busday_count(a, cut, holidays=holidays) / np.busday_count(a, z, holidays=holidays)

    expected = sum(v * share(m) for m, v in zip(t.month, t.target_amount))
    plain = not isinstance(manager, str) and not isinstance(category, str)
    has_prior = m1 - n >= FIRST
    act = lambda d: d.customer_id[d.customer_id != ""].nunique()
    rev, tgt = cur.net.sum(), t.target_amount.sum()
    return dict(net_revenue=rev, target=tgt, attainment=rev / tgt if plain else np.nan, expected_to_date=expected,
                pace_attainment=rev / expected if plain else np.nan,
                prior_revenue=prv.net.sum() if has_prior else np.nan,
                change_vs_prior=rev / prv.net.sum() - 1 if has_prior else np.nan,
                active_customers=act(cur), prior_active_customers=act(prv) if has_prior else 0)


# ---- 1. Case reference figures
a = kpis("2026-11", "2026-11", None, None, None)
nth = kpis("2026-11", "2026-11", "North", None, None)
check("Reference: Month A revenue", a["net_revenue"], 900_000)
check("Reference: Month A target", a["target"], 1_000_000)
check("Reference: Month A attainment", a["attainment"], 0.90, 1e-9)
check("Reference: North revenue", nth["net_revenue"], 270_000)
check("Reference: North target", nth["target"], 300_000)
check("Reference: North attainment", nth["attainment"], 0.90, 1e-9)

# ---- 2. pandas vs. SQL for every filter scenario
ref = pd.read_csv(RES / "reference_kpis.csv")
for r in ref.itertuples():
    for k, v in kpis(r.from_month, r.to_month, r.region, r.manager, r.category).items():
        check(f"{r.scenario}: {k}", v, getattr(r, k), 1e-6 if ("attain" in k or "change" in k) else 0.01)

# ---- 3. Structural rules
by_region = sum(kpis("2026-11", "2026-11", x, None, None)["net_revenue"] for x in ["North", "South", "West"])
check("Regions add up to the total", by_region, a["net_revenue"])
check("Target does not move under a product filter", ref.loc[ref.category.notna(), "target"].iloc[0], a["target"])
fact = pd.read_csv(ROOT / "data/model/fact_sales.csv")
check("One row per sale_id in fact_sales", fact.sale_id.nunique(), len(fact))
check("No sale without a region", fact.region_key.isna().sum(), 0)
sales_raw = pd.read_csv(RAW / "sales.csv")
rows = pd.read_csv(ROOT / "data/model/load_info.csv").iloc[0]
check("Rows received = loaded + quarantined + older copies", rows.rows_loaded + rows.rows_quarantined
      + (len(sales_raw) - sales_raw.sale_id.nunique()), len(sales_raw))

# ---- 4. Finance ledger (reported, not forced to pass)
gl = pd.read_csv(RAW / "finance_gl_monthly.csv")
gl["month"] = pd.PeriodIndex(gl.month, freq="M")
mine = s.groupby(["month", "region_id"]).net.sum().reset_index().merge(gl, on=["month", "region_id"])
mine["diff"] = (mine.net - mine.gl_net_revenue).round(2)
exceptions = mine[mine["diff"].abs() > 1]
check("Finance: total over all closed months", mine.net.sum(), gl.gl_net_revenue.sum(), 1)
check("Finance: exceptions found = exceptions listed by SQL", len(exceptions),
      (pd.read_csv(RES / "reconciliation.csv").result != "Match").sum())

out = pd.DataFrame(checks, columns=["check", "independent_value", "expected_or_sql_value", "result"])
out.to_csv(RES / "validation_report.csv", index=False)
print(out[out.result == "FAIL"].to_string() if (out.result == "FAIL").any() else "No failures.")
print(f"{(out.result == 'PASS').sum()} of {len(out)} checks passed.")
print(f"Finance ledger: {len(mine) - len(exceptions)} of {len(mine)} region-months match within $1. Open items:")
print(exceptions[["month", "region_id", "diff"]].to_string(index=False))
sys.exit(int((out.result == "FAIL").any()))
