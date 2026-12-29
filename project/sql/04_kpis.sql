-- 04 | The official KPI definitions, in one place. The DAX measures and the web dashboard follow this file.
--
-- kpi(from_month, to_month, region, manager, category): pass NULL for "All".
--   net_revenue       net_amount of Completed lines, dated by sale_date
--   target            region x month targets, each counted once; ignores manager and category
--   attainment        SUM(revenue) / SUM(target); blank under a manager or category filter
--   expected_to_date  target x elapsed business days / business days in the month
--   prior_revenue     the same number of months immediately before; a partial month is compared
--                     with the same day-of-month range
--   active_customers  distinct known customers with at least one valid sale in the period
CREATE OR REPLACE MACRO model.kpi(from_month, to_month, p_region, p_manager, p_category) AS TABLE
WITH bounds AS (
    SELECT CAST(from_month AS DATE)                                   AS start_d,
           least(last_day(CAST(to_month AS DATE)), li.data_through)   AS end_d,
           datediff('month', CAST(from_month AS DATE), CAST(to_month AS DATE)) + 1 AS n_months,
           li.data_through
    FROM model.load_info li
), windows AS (
    SELECT *, CAST(start_d - to_months(n_months) AS DATE) AS prev_start,
           CASE WHEN end_d = last_day(end_d) THEN last_day(CAST(end_d - to_months(n_months) AS DATE))
                ELSE CAST(end_d - to_months(n_months) AS DATE) END AS prev_end
    FROM bounds
), sales AS (
    SELECT f.date, f.net_amount, f.customer_key
    FROM model.fact_sales f
    JOIN model.dim_region r USING (region_key)
    JOIN model.dim_salesperson s USING (salesperson_key)
    JOIN model.dim_product p USING (product_key)
    WHERE f.is_valid_sale = 1
      AND (p_region   IS NULL OR r.region_name  = p_region)
      AND (p_manager  IS NULL OR s.manager_name = p_manager)
      AND (p_category IS NULL OR p.category     = p_category)
), pace AS (
    SELECT d.month_start,
           sum(d.is_business_day) FILTER (d.date <= w.data_through) / sum(d.is_business_day) AS elapsed_share
    FROM model.dim_date d, windows w GROUP BY ALL
), tgt AS (
    SELECT sum(t.target_amount) AS target, sum(t.target_amount * coalesce(pace.elapsed_share, 0)) AS expected_to_date
    FROM model.fact_targets t
    JOIN model.dim_region r USING (region_key)
    JOIN pace USING (month_start), windows w
    WHERE t.month_start BETWEEN w.start_d AND CAST(to_month AS DATE)
      AND (p_region IS NULL OR r.region_name = p_region)
), cur AS (
    SELECT coalesce(sum(net_amount), 0) AS net_revenue,
           count(DISTINCT customer_key) FILTER (customer_key <> 0) AS active_customers
    FROM sales, windows w WHERE date BETWEEN w.start_d AND w.end_d
), prv AS (
    SELECT sum(net_amount) AS prior_revenue,
           count(DISTINCT customer_key) FILTER (customer_key <> 0) AS prior_active_customers
    FROM sales, windows w
    WHERE date BETWEEN w.prev_start AND w.prev_end AND w.prev_start >= (SELECT min(date) FROM model.dim_date)
)
SELECT cur.net_revenue, tgt.target,
       CASE WHEN p_manager IS NULL AND p_category IS NULL THEN cur.net_revenue / tgt.target END            AS attainment,
       tgt.expected_to_date,
       CASE WHEN p_manager IS NULL AND p_category IS NULL THEN cur.net_revenue / tgt.expected_to_date END  AS pace_attainment,
       prv.prior_revenue,
       cur.net_revenue / prv.prior_revenue - 1                                                             AS change_vs_prior,
       cur.active_customers, prv.prior_active_customers
FROM cur, prv, tgt;

-- Region x month mart used for the trend, the alerts and the reconciliation.
CREATE OR REPLACE VIEW model.region_month AS
WITH s AS (
    SELECT date_trunc('month', date)::DATE AS month_start, region_key,
           sum(net_amount) FILTER (is_valid_sale = 1) AS net_revenue,
           count(DISTINCT customer_key) FILTER (is_valid_sale = 1 AND customer_key <> 0) AS active_customers
    FROM model.fact_sales GROUP BY ALL
)
SELECT t.month_start, r.region_key, r.region_name, s.net_revenue, t.target_amount,
       s.net_revenue / t.target_amount AS attainment, s.net_revenue - t.target_amount AS gap, s.active_customers
FROM model.fact_targets t JOIN model.dim_region r USING (region_key) LEFT JOIN s USING (month_start, region_key)
ORDER BY 1, 2;
