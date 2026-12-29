"""Generate the synthetic raw files for the Sales KPI dashboard.

Everything here is invented: company, people, customers, amounts. The seed is
fixed, so every run writes identical files.

November 2026 is pinned to the reference figures of the case study
(total $900,000 vs. $1,000,000 target; North $270,000 vs. $300,000).
All other months, the South/West split and the quality defects are assumptions
documented in docs/data_notes.md.

Run:  python src/generate_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from pandas.tseries.holiday import USFederalHolidayCalendar

SEED = 20261222
DATA_THROUGH = pd.Timestamp("2026-12-21")
EXPORTED_AT = "2026-12-22 06:00:00"
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
rng = np.random.default_rng(SEED)

REGIONS = {1: "North", 2: "South", 3: "West"}
STATES = {
    1: ["IL", "OH", "MI", "PA", "NY", "MA", "MN", "WI"],
    2: ["TX", "FL", "GA", "NC", "TN", "VA", "AL"],
    3: ["CA", "WA", "OR", "AZ", "CO", "NV", "UT"],
}

# ---------------------------------------------------------------- products
PRODUCTS = [
    ("Cordless Drill Kit", "Power Tools", 289), ("Angle Grinder", "Power Tools", 159),
    ("Rotary Hammer", "Power Tools", 525), ("Table Saw", "Power Tools", 899),
    ("Impact Wrench", "Power Tools", 345), ("Pallet Jack", "Material Handling", 640),
    ("Electric Stacker", "Material Handling", 5850), ("Platform Truck", "Material Handling", 310),
    ("Hydraulic Lift Table", "Material Handling", 1890), ("Drum Dolly", "Material Handling", 145),
    ("Portable Generator 7kW", "Compressors & Generators", 1650),
    ("Rotary Screw Compressor", "Compressors & Generators", 6400),
    ("Pancake Compressor", "Compressors & Generators", 235),
    ("Air Dryer", "Compressors & Generators", 1240), ("Inverter Generator", "Compressors & Generators", 1120),
    ("Workbench 72in", "Shop Equipment", 780), ("Tool Cabinet", "Shop Equipment", 1150),
    ("Welding Station", "Shop Equipment", 2750), ("Bench Grinder", "Shop Equipment", 265),
    ("Parts Washer", "Shop Equipment", 960), ("Hard Hat Case (20)", "Safety & PPE", 420),
    ("Fall Protection Kit", "Safety & PPE", 385), ("Respirator Kit", "Safety & PPE", 180),
    ("Eyewash Station", "Safety & PPE", 610),
]
products = pd.DataFrame(PRODUCTS, columns=["product_name", "category", "list_price"])
products.insert(0, "product_id", [f"P-{i:03d}" for i in range(1, len(products) + 1)])

# ---------------------------------------------------------------- people
# (salesperson_id, name, manager, region_id, active_from, active_to)
PEOPLE = [
    ("S01", "Avery Collins", "Dana Whitfield", 1), ("S02", "Jordan Pike", "Dana Whitfield", 1),
    ("S03", "Riley Novak", "Dana Whitfield", 1), ("S04", "Casey Lindgren", "Morgan Ellery", 1),
    ("S05", "Quinn Barros", "Morgan Ellery", 1), ("S06", "Taylor Okafor", "Morgan Ellery", 1),
    ("S07", "Reese Calloway", "Jamie Prescott", 2), ("S08", "Emerson Vance", "Jamie Prescott", 2),
    ("S09", "Skyler Boone", "Jamie Prescott", 2), ("S10", "Hayden Marsh", "Jamie Prescott", 2),
    ("S11", "Parker Dillon", "Robin Castellano", 2), ("S12", "Rowan Tate", "Robin Castellano", 2),
    ("S13", "Finley Ashworth", "Robin Castellano", 2), ("S14", "Sawyer Lund", "Robin Castellano", 2),
    ("S15", "Drew Nakamura", "Alex Thornbury", 3), ("S16", "Blake Ferrer", "Alex Thornbury", 3),
    ("S17", "Kendall Rhodes", "Alex Thornbury", 3), ("S18", "Peyton Sloan", "Sam Okonkwo", 3),
    ("S19", "Lane Whitaker", "Sam Okonkwo", 3), ("S20", "Marlow Greer", "Sam Okonkwo", 3),
]
LEAVERS = {"S16": pd.Timestamp("2026-08-31"), "S19": pd.Timestamp("2026-09-30")}
TRANSFER_ID, TRANSFER_DATE = "S10", pd.Timestamp("2026-04-01")  # South -> North
rows = []
for sid, name, mgr, reg in PEOPLE:
    end = LEAVERS.get(sid)
    if sid == TRANSFER_ID:
        rows.append((sid, name, mgr, reg, "2023-01-01", "2026-03-31"))
        rows.append((sid, name, "Morgan Ellery", 1, "2026-04-01", ""))
    else:
        rows.append((sid, name, mgr, reg, "2023-01-01", end.strftime("%Y-%m-%d") if end is not None else ""))
people = pd.DataFrame(rows, columns=["salesperson_id", "salesperson_name", "manager_name",
                                     "region_id", "active_from", "active_to"])

# ---------------------------------------------------------------- customers
A = ["Cedar", "Summit", "Iron", "Blue Mesa", "Lakeshore", "Granite", "Prairie", "Harbor", "Copper",
     "Redwood", "Pioneer", "Keystone", "Silver Creek", "Maple", "Canyon", "Beacon", "Sterling", "Frontier"]
B = ["Fabrication", "Contractors", "Builders", "Logistics", "Machining", "Plumbing", "Electric",
     "Maintenance", "Warehousing", "Construction", "Auto Works", "Metalworks"]
names = [f"{a} {b}" for a in A for b in B]
rng.shuffle(names)
reps_by_region = {r: [p[0] for p in PEOPLE if p[3] == r] for r in REGIONS}
cust = []
for i, (reg, n) in enumerate([(1, 66), (2, 88), (3, 58)]):
    for _ in range(n):
        k = len(cust)
        cust.append((f"C-{k+1:04d}", names[k], rng.choice(["Contractor", "Manufacturer", "Distributor"], p=[.5, .32, .18]),
                     rng.choice(STATES[reg]), reg, reps_by_region[reg][k % len(reps_by_region[reg])],
                     rng.lognormal(0, .75)))
cust = pd.DataFrame(cust, columns=["customer_id", "customer_name", "segment", "state", "region_id", "rep", "w"])
customers = cust[["customer_id", "customer_name", "segment", "state"]]

# ---------------------------------------------------------------- monthly plan
months = pd.date_range("2025-01-01", "2026-12-01", freq="MS")
SEASON = {1: .90, 2: .92, 3: 1.02, 4: 1.03, 5: 1.05, 6: 1.04, 7: .98, 8: 1.0, 9: 1.03, 10: 1.05, 11: .98, 12: .96}
BASE = {1: 262_000, 2: 352_000, 3: 262_000}
targets, plan = [], {}
for i, m in enumerate(months):
    for r in REGIONS:
        t = round(BASE[r] * (1 + .0050 * i) * SEASON[m.month] / 5000) * 5000
        a = rng.normal({1: .965, 2: 1.005, 3: .99}[r], .025)
        targets.append([m, r, t])
        plan[(m, r)] = [t, round(t * a, 2)]
OVERRIDE = {  # (target, revenue) -- November is the case reference, the West slide is a planted story
    ("2026-08-01", 3): (290_000, 285_640.25), ("2026-09-01", 3): (300_000, 277_315.80),
    ("2026-10-01", 1): (305_000, 288_902.40), ("2026-10-01", 2): (405_000, 402_187.65),
    ("2026-10-01", 3): (305_000, 253_418.90),
    ("2026-11-01", 1): (300_000, 270_000.00), ("2026-11-01", 2): (400_000, 410_000.00),
    ("2026-11-01", 3): (300_000, 220_000.00),
    ("2026-12-01", 1): (295_000, 193_774.10), ("2026-12-01", 2): (395_000, 274_928.35),
    ("2026-12-01", 3): (295_000, 139_406.55),  # December: month to date
}
for (m, r), v in OVERRIDE.items():
    plan[(pd.Timestamp(m), r)] = list(v)
targets = pd.DataFrame([(m.strftime("%Y-%m-%d"), r, plan[(m, r)][0]) for m, r, _ in targets],
                       columns=["month", "region_id", "target_amount"])
holidays = USFederalHolidayCalendar().holidays("2025-01-01", "2026-12-31", return_name=True)

# ---------------------------------------------------------------- transactions
price = products.set_index("product_id")["list_price"]
pw = (1 / price ** .35).to_numpy()
pw = pw / pw.sum()
lines, order_no, sale_no = [], 100_000, 500_000
for m in months:
    last = min(m + pd.offsets.MonthEnd(0), DATA_THROUGH)
    days = [d for d in pd.date_range(m, last) if d.dayofweek < 6 and d not in holidays.index]
    dw = np.array([.12 if d.dayofweek == 5 else 1.0 for d in days]); dw /= dw.sum()
    for r in REGIONS:
        pool = cust[cust.region_id == r].copy()
        if r == 1 and m >= TRANSFER_DATE:  # the transferred rep picks up part of a North book
            idx = pool.index[::9]
            pool.loc[idx, "rep"] = TRANSFER_ID
        if r == 2 and m >= TRANSFER_DATE:
            pool.loc[pool.rep == TRANSFER_ID, "rep"] = "S09"
        for sid, end in LEAVERS.items():   # most accounts of a leaver go quiet
            if m > end:
                own = pool.index[pool.rep == sid]
                pool = pool.drop(own[len(own) // 5:])
                pool.loc[pool.rep == sid, "rep"] = "S17" if sid == "S16" else "S20"
        w = (pool.w / pool.w.sum()).to_numpy()
        goal, done, block = plan[(m, r)][1], 0.0, []
        while done < goal:
            c = pool.iloc[rng.choice(len(pool), p=w)]
            d = days[rng.choice(len(days), p=dw)]
            recent = (DATA_THROUGH - d).days < 50
            p = [.875, .035, .025, .065] if recent else [.938, .035, .025, .002]
            status = rng.choice(["Completed", "Cancelled", "Returned", "Pending"], p=p)
            order_no += 1
            for pid in rng.choice(products.product_id, size=rng.choice([1, 2, 3, 4], p=[.4, .3, .2, .1]), replace=False, p=pw):
                q = int(rng.integers(1, 3) if price[pid] > 2000 else rng.integers(1, 7))
                net = q * price[pid] * (1 - .02 - .18 * rng.beta(2, 3))
                sale_no += 1
                block.append([f"L{sale_no}", f"SO-{order_no}", d, c.rep, c.customer_id, pid, q, net, status, r])
                if status == "Completed":
                    done += net
                    if done >= goal:
                        break
        b = pd.DataFrame(block, columns=["sale_id", "order_id", "sale_date", "salesperson_id", "customer_id",
                                         "product_id", "quantity", "net_amount", "status", "region_id"])
        ok = b.status == "Completed"
        b["net_amount"] = (b.net_amount * goal / b.net_amount[ok].sum()).round(2)
        big = b.net_amount[ok].idxmax()
        b.loc[big, "net_amount"] = round(b.loc[big, "net_amount"] + goal - b.net_amount[ok].sum(), 2)
        lines.append(b)
truth = pd.concat(lines, ignore_index=True)

# Official monthly ledger (Finance). Built from the clean lines, before defects are injected.
ok = truth[truth.status == "Completed"].copy()
ok["month"] = ok.sale_date.values.astype("datetime64[M]")
gl = ok.groupby(["month", "region_id"], as_index=False).net_amount.sum()
gl = gl[gl.month < "2026-12-01"].rename(columns={"net_amount": "gl_net_revenue"})
# One genuine timing difference: a South order invoiced in March was posted by Finance in April.
mar = ok[(ok.region_id == 2) & (ok.month == "2026-03-01")].groupby("order_id").net_amount.sum()
late = round(float(mar.iloc[(mar - 4250).abs().argmin()]), 2)
gl.loc[(gl.region_id == 2) & (gl.month == "2026-03-01"), "gl_net_revenue"] -= late
gl.loc[(gl.region_id == 2) & (gl.month == "2026-04-01"), "gl_net_revenue"] += late
gl["gl_net_revenue"] = gl.gl_net_revenue.round(2)
gl["month"] = gl.month.dt.strftime("%Y-%m-%d")

# ---------------------------------------------------------------- inject defects
raw = truth.copy()
raw["exported_at"] = EXPORTED_AT
pick = lambda df, n: df.sample(n=n, random_state=int(rng.integers(1e9))).index
blank_ok = raw[(raw.status == "Completed")]
raw.loc[pick(blank_ok, 12), "product_id"] = "P-999"           # not in the product master
raw.loc[pick(blank_ok, 9), "customer_id"] = ""                # missing customer
late_ix = raw[(raw.salesperson_id == "S17") & (raw.sale_date.between("2026-09-01", "2026-09-12"))].index[:5]
raw.loc[late_ix, "salesperson_id"] = "S16"                    # booked to a rep who had already left

dup = raw.loc[pick(raw[raw.sale_date < "2026-12-01"], 150)].copy()
nov_west = raw[(raw.region_id == 3) & (raw.sale_date.between("2026-11-01", "2026-11-30")) & (raw.status == "Completed")]
dup = pd.concat([dup, raw.loc[pick(nov_west, 9)]]).drop_duplicates("sale_id")
dup["exported_at"] = "2026-12-21 06:00:00"                    # older copy of the same line
stale = pick(dup[dup.status == "Completed"], 22)
dup.loc[stale, "status"] = "Pending"                          # ... which was still pending then
bad = raw[raw.status == "Completed"].sample(4, random_state=7).copy()
bad["sale_id"] = [f"L9{i:05d}" for i in range(4)]
bad["order_id"] = [f"SO-9{i:05d}" for i in range(4)]
bad["net_amount"] = np.nan                                    # no amount: must be quarantined
raw = pd.concat([raw, dup, bad]).sort_values(["sale_date", "sale_id", "exported_at"], ignore_index=True)

# ---------------------------------------------------------------- the managers' own spreadsheets
raw["month"] = raw.sale_date.values.astype("datetime64[M]")
raw["gross"] = raw.quantity * raw.product_id.map(price).fillna(0)
latest = raw.drop_duplicates("sale_id", keep="last")
sheets = []
for m in months[(months >= "2026-01-01") & (months < "2026-12-01")]:
    L, R = latest[latest.month == m], raw[raw.month == m]
    n = L[(L.region_id == 1) & (L.status == "Completed") & L.net_amount.notna()]
    n_val = n.gross.where(n.gross > 0, n.net_amount).sum()                       # list price, ignores discounts
    s_val = L[(L.region_id == 2) & L.status.isin(["Completed", "Pending"])].net_amount.sum()  # counts open orders
    w_val = R[(R.region_id == 3) & (R.status != "Cancelled")
              & ~((R.status == "Pending"))].net_amount.sum()                    # keeps returns and duplicate rows
    if m == pd.Timestamp("2026-11-01"):
        s_val += 1200                                                            # typed by hand, no backup
    sheets += [(m.strftime("%Y-%m-%d"), 1, round(n_val, 2)), (m.strftime("%Y-%m-%d"), 2, round(s_val, 2)),
               (m.strftime("%Y-%m-%d"), 3, round(w_val, 2))]
sheets = pd.DataFrame(sheets, columns=["month", "region_id", "reported_sales"])

# cosmetic defects: status spelling and US-style dates in the West export
v = pick(raw, 420)
raw.loc[v, "status"] = [rng.choice([s.upper(), f" {s.lower()}", f"{s} "]) for s in raw.loc[v, "status"]]
us = raw.region_id == 3
raw["sale_date"] = np.where(us, raw.sale_date.dt.strftime("%m/%d/%Y"), raw.sale_date.dt.strftime("%Y-%m-%d"))
raw = raw[["sale_id", "order_id", "sale_date", "salesperson_id", "customer_id", "product_id", "quantity",
           "net_amount", "status", "exported_at"]]

access = pd.DataFrame([
    ("north.director@example.com", 1), ("south.director@example.com", 2), ("west.director@example.com", 3),
    *[("ceo@example.com", r) for r in REGIONS]], columns=["user_email", "region_id"])

RAW.mkdir(parents=True, exist_ok=True)
out = {
    "sales": raw, "targets": targets, "people": people, "products": products, "customers": customers,
    "regions": pd.DataFrame(list(REGIONS.items()), columns=["region_id", "region_name"]),
    "finance_gl_monthly": gl, "manager_sheets": sheets, "user_region_access": access,
    "us_federal_holidays": pd.DataFrame({"date": holidays.index.strftime("%Y-%m-%d"), "holiday_name": holidays.values}),
}
for name, df in out.items():
    df.to_csv(RAW / f"{name}.csv", index=False, lineterminator="\n", float_format="%.2f" if name in ("sales", "finance_gl_monthly", "manager_sheets") else None)
    print(f"{name:22s}{len(df):>7,} rows")
