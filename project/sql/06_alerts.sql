-- 06 | Proposed alerts. Thresholds are assumptions to agree with the sales director.
--   A1 month to date: revenue below 90% of the target expected by now (business-day pace)
--   A2 closed months: attainment below 95% for two months in a row
--   A3 last closed month: active customers 20% or more below the average of the three months before
--   A4 last closed month does not reconcile to Finance within $1
--   A5 the data is more than one business day old when the report refreshes
CREATE OR REPLACE TABLE results.alerts AS
WITH p AS (
    SELECT date_trunc('month', data_through)::DATE AS mtd, data_through, refreshed_at,
           (date_trunc('month', data_through) - INTERVAL 1 MONTH)::DATE AS closed
    FROM model.load_info
), pace AS (
    SELECT m.region_name, m.month_start,
           m.net_revenue / (m.target_amount * (SELECT sum(is_business_day) FILTER (date <= p.data_through) / sum(is_business_day)
                                               FROM model.dim_date WHERE month_start = p.mtd)) AS v
    FROM model.region_month m, p WHERE m.month_start = p.mtd
), hist AS (
    SELECT m.*, lag(attainment) OVER w AS prev_att,
           avg(active_customers) OVER (PARTITION BY region_name ORDER BY month_start ROWS BETWEEN 3 PRECEDING AND 1 PRECEDING) AS avg3
    FROM model.region_month m WINDOW w AS (PARTITION BY region_name ORDER BY month_start)
)
SELECT 'A1' AS rule, region_name, month_start, 'Month to date is at ' || round(v * 100, 1) || '% of the expected pace' AS message
FROM pace WHERE v < 0.90
UNION ALL
SELECT 'A2', region_name, month_start, 'Second month in a row below 95% of target (' || round(prev_att * 100, 1) || '%, then ' || round(attainment * 100, 1) || '%)'
FROM hist, p WHERE month_start = p.closed AND attainment < 0.95 AND prev_att < 0.95
UNION ALL
SELECT 'A3', region_name, month_start, 'Active customers fell to ' || active_customers || ', from an average of ' || round(avg3, 0)::INT || ' in the three months before'
FROM hist, p WHERE month_start = p.closed AND active_customers <= 0.8 * avg3
UNION ALL
SELECT 'A4', r.region_name, r.month_start, 'Differs from the Finance ledger by $' || r.difference
FROM results.reconciliation r, p WHERE r.month_start = p.closed AND r.result <> 'Match'
UNION ALL
SELECT 'A5', 'All', p.mtd, 'Latest sale is dated ' || p.data_through
FROM p WHERE (SELECT sum(is_business_day) FROM model.dim_date WHERE date > p.data_through AND date < p.refreshed_at::DATE) >= 1
ORDER BY 1, 2;
