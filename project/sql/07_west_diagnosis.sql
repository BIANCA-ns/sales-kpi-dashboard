-- 07 | Where the West shortfall sits. Two reps left (Aug 31 and Sep 30, 2026).
-- "Book" = a customer's main rep by West revenue from January to August 2026.
CREATE OR REPLACE TABLE results.west_diagnosis AS
WITH s AS (
    SELECT f.*, p.salesperson_id FROM model.fact_sales f
    JOIN model.dim_salesperson p USING (salesperson_key)
    WHERE f.is_valid_sale = 1 AND f.region_key = 3 AND f.customer_key <> 0
), book AS (
    SELECT customer_key, arg_max(salesperson_id, rev) AS main_rep
    FROM (SELECT customer_key, salesperson_id, sum(net_amount) AS rev FROM s
          WHERE date BETWEEN '2026-01-01' AND '2026-08-31' GROUP BY ALL) GROUP BY 1
)
SELECT CASE WHEN main_rep IN ('S16', 'S19') THEN 'Accounts of the two reps who left'
            WHEN main_rep IS NULL THEN 'No purchase from January to August'
            ELSE 'All other West accounts' END AS account_group,
       round(sum(net_amount) FILTER (date BETWEEN '2026-06-01' AND '2026-08-31') / 3, 2) AS avg_month_jun_aug,
       coalesce(sum(net_amount) FILTER (date BETWEEN '2026-11-01' AND '2026-11-30'), 0)  AS november,
       november - avg_month_jun_aug                                                       AS change,
       round(count(DISTINCT customer_key || '|' || date_trunc('month', date)) FILTER (date BETWEEN '2026-06-01' AND '2026-08-31') / 3, 1) AS avg_active_jun_aug,
       count(DISTINCT customer_key) FILTER (date BETWEEN '2026-11-01' AND '2026-11-30')  AS active_november
FROM s LEFT JOIN book USING (customer_key)
GROUP BY 1 ORDER BY 1;
