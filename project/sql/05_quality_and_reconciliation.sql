-- 05 | Data-quality log, reconciliation to Finance, and why the three spreadsheets disagree.
CREATE SCHEMA IF NOT EXISTS results;

CREATE OR REPLACE TABLE results.quality_log AS
SELECT * FROM (VALUES
 (1, 'Repeated sale lines',            (SELECT count(*) FROM stg.sales_typed WHERE version_rank > 1),
     'Kept only the latest export of each sale_id'),
 (2, 'Status spelled inconsistently',  (SELECT count(*) FROM raw.sales WHERE status NOT IN ('Completed','Cancelled','Returned','Pending')),
     'Trimmed and standardized'),
 (3, 'Dates in MM/DD/YYYY',            (SELECT count(*) FROM raw.sales WHERE sale_date LIKE '%/%'),
     'Parsed to ISO dates'),
 (4, 'Product code not in the master', (SELECT count(*) FROM model.fact_sales WHERE product_key = 0),
     'Counted in revenue under "Unknown product"'),
 (5, 'Missing customer',               (SELECT count(*) FROM model.fact_sales WHERE customer_key = 0),
     'Counted in revenue, not counted as an active customer'),
 (6, 'Sale booked to a rep who had left', (SELECT count(*) FROM model.fact_sales WHERE is_after_rep_left = 1),
     'Kept in the rep''s last region and flagged'),
 (7, 'Missing amount',                 (SELECT count(*) FROM stg.quarantine),
     'Quarantined: excluded until Sales Ops fills the amount')
) t(check_id, issue, rows_affected, treatment);

-- Finance ledger vs. dashboard, every closed month and region. Tolerance: $1.
CREATE OR REPLACE TABLE results.reconciliation AS
SELECT m.month_start, m.region_name, m.net_revenue AS dashboard_revenue, g.gl_net_revenue AS finance_revenue,
       m.net_revenue - g.gl_net_revenue AS difference,
       CASE WHEN abs(m.net_revenue - g.gl_net_revenue) <= 1 THEN 'Match' ELSE 'Investigate' END AS result
FROM model.region_month m JOIN raw.finance_gl g ON g.month = m.month_start AND g.region_id = m.region_key
ORDER BY 1, 2;

-- Spreadsheet bridge: what each manager reported, minus each rule difference, equals the official figure.
CREATE OR REPLACE TABLE results.spreadsheet_bridge AS
WITH line AS (
    SELECT date_trunc('month', date)::DATE AS month_start, region_key,
           sum(coalesce(gross_amount, net_amount) - net_amount) FILTER (status = 'Completed') AS discounts,
           sum(net_amount) FILTER (status = 'Pending')   AS pending,
           sum(net_amount) FILTER (status = 'Returned')  AS returned
    FROM model.fact_sales GROUP BY ALL
), dup AS (   -- older copies of a line that a plain SUM over the export would add again
    SELECT date_trunc('month', t.sale_date)::DATE AS month_start, f.region_key, sum(t.net_amount) AS duplicates
    FROM stg.sales_typed t JOIN model.fact_sales f USING (sale_id)
    WHERE t.version_rank > 1 AND t.status IN ('Completed', 'Returned')
    GROUP BY ALL
), b AS (
    SELECT s.month AS month_start, r.region_name, s.reported_sales, m.net_revenue AS official_revenue,
           CASE r.region_name WHEN 'North' THEN coalesce(l.discounts, 0) ELSE 0 END AS list_price_not_net,
           CASE r.region_name WHEN 'South' THEN coalesce(l.pending, 0)   ELSE 0 END AS pending_orders,
           CASE r.region_name WHEN 'West'  THEN coalesce(l.returned, 0)  ELSE 0 END AS returned_orders,
           CASE r.region_name WHEN 'West'  THEN coalesce(d.duplicates, 0) ELSE 0 END AS duplicate_rows
    FROM raw.manager_sheets s
    JOIN model.dim_region r ON r.region_key = s.region_id
    JOIN model.region_month m ON m.month_start = s.month AND m.region_key = s.region_id
    LEFT JOIN line l ON l.month_start = s.month AND l.region_key = s.region_id
    LEFT JOIN dup d ON d.month_start = s.month AND d.region_key = s.region_id
)
SELECT *, reported_sales - official_revenue AS total_difference,
       reported_sales - official_revenue - list_price_not_net - pending_orders - returned_orders - duplicate_rows AS unexplained
FROM b ORDER BY 1, 2;

-- What the two classic modeling mistakes would have done.
CREATE OR REPLACE TABLE results.modeling_traps AS
SELECT 'November target if targets are joined to every sale line' AS mistake,
       (SELECT sum(t.target_amount) FROM model.fact_sales f JOIN model.fact_targets t
         ON t.region_key = f.region_key AND t.month_start = date_trunc('month', f.date)
        WHERE f.is_valid_sale = 1 AND t.month_start = DATE '2026-11-01') AS wrong_value,
       (SELECT sum(target_amount) FROM model.fact_targets WHERE month_start = DATE '2026-11-01') AS right_value
UNION ALL
SELECT 'All-time revenue if people are joined on salesperson_id only',
       (SELECT sum(s.net_amount) FROM stg.sales s JOIN raw.people p USING (salesperson_id) WHERE s.status = 'Completed'),
       (SELECT sum(net_amount) FROM model.fact_sales WHERE is_valid_sale = 1)
UNION ALL
SELECT 'November attainment if regional percentages are averaged',
       (SELECT avg(attainment) FROM model.region_month WHERE month_start = DATE '2026-11-01'),
       (SELECT sum(net_revenue) / sum(target_amount) FROM model.region_month WHERE month_start = DATE '2026-11-01');
