-- 03 | Star schema: facts at their own grain, sharing dim_date and dim_region.
CREATE SCHEMA IF NOT EXISTS model;

CREATE OR REPLACE TABLE model.dim_region AS
SELECT region_id AS region_key, region_name FROM raw.regions ORDER BY 1;

CREATE OR REPLACE TABLE model.dim_date AS
SELECT
    CAST(d AS DATE)                                     AS date,
    CAST(date_trunc('month', d) AS DATE)                AS month_start,
    strftime(d, '%b %Y')                                AS month_label,
    'Q' || quarter(d) || ' ' || year(d)                 AS quarter_label,
    year(d)                                             AS year,
    h.holiday_name,
    CAST(isodow(d) <= 5 AND h.date IS NULL AS INTEGER)  AS is_business_day
FROM generate_series(DATE '2025-01-01', DATE '2026-12-31', INTERVAL 1 DAY) AS t(d)
LEFT JOIN raw.holidays h ON h.date = CAST(d AS DATE)
ORDER BY 1;

-- One row per assignment, not per person: a rep who changes region gets a second row (SCD type 2).
CREATE OR REPLACE TABLE model.dim_salesperson AS
SELECT
    row_number() OVER (ORDER BY salesperson_id, active_from) AS salesperson_key,
    salesperson_id, salesperson_name, manager_name,
    region_id AS region_key, active_from, active_to
FROM raw.people
ORDER BY 1;

-- Key 0 = Unknown, so a sale with a bad code still counts in the total and stays visible.
CREATE OR REPLACE TABLE model.dim_product AS
SELECT 0 AS product_key, 'n/a' AS product_id, 'Unknown product' AS product_name, 'Unknown' AS category, NULL AS list_price
UNION ALL
SELECT row_number() OVER (ORDER BY product_id), product_id, product_name, category, list_price FROM raw.products
ORDER BY 1;

CREATE OR REPLACE TABLE model.dim_customer AS
SELECT 0 AS customer_key, 'n/a' AS customer_id, 'Unknown customer' AS customer_name, 'Unknown' AS segment, 'n/a' AS state
UNION ALL
SELECT row_number() OVER (ORDER BY customer_id), customer_id, customer_name, segment, state FROM raw.customers
ORDER BY 1;

-- Grain: one sale line. The region is the one the rep belonged to ON THE SALE DATE.
-- ASOF join = latest assignment that started on or before the sale, so it can never fan out.
CREATE OR REPLACE TABLE model.fact_sales AS
SELECT
    s.sale_id,
    s.order_id,
    s.sale_date                                        AS date,
    p.region_key,
    p.salesperson_key,
    COALESCE(c.customer_key, 0)                        AS customer_key,
    COALESCE(pr.product_key, 0)                        AS product_key,
    s.quantity,
    CAST(s.quantity * pr.list_price AS DECIMAL(14, 2)) AS gross_amount,
    s.net_amount,
    s.status,
    CAST(s.status = 'Completed' AS INTEGER)            AS is_valid_sale,
    CAST(s.sale_date > p.active_to AS INTEGER)         AS is_after_rep_left
FROM stg.sales s
ASOF LEFT JOIN model.dim_salesperson p
       ON s.salesperson_id = p.salesperson_id AND s.sale_date >= p.active_from
LEFT JOIN model.dim_customer c ON c.customer_id = s.customer_id
LEFT JOIN model.dim_product pr ON pr.product_id = s.product_id
ORDER BY s.sale_date, s.sale_id;
UPDATE model.fact_sales SET is_after_rep_left = 0 WHERE is_after_rep_left IS NULL;

-- Grain: one region x one month. Never joined to fact_sales.
CREATE OR REPLACE TABLE model.fact_targets AS
SELECT CAST(month AS DATE) AS month_start, region_id AS region_key, CAST(target_amount AS DECIMAL(14, 2)) AS target_amount
FROM raw.targets ORDER BY 1, 2;

-- Same grain as targets. Closed months only: Finance has not posted December yet.
CREATE OR REPLACE TABLE model.fact_finance AS
SELECT CAST(month AS DATE) AS month_start, region_id AS region_key, CAST(gl_net_revenue AS DECIMAL(14, 2)) AS finance_revenue
FROM raw.finance_gl ORDER BY 1, 2;

CREATE OR REPLACE TABLE model.user_region_access AS
SELECT user_email, region_id AS region_key FROM raw.access;

CREATE OR REPLACE TABLE model.load_info AS
SELECT max(exported_at) AS refreshed_at, max(sale_date) AS data_through,
       (SELECT count(*) FROM raw.sales) AS rows_received,
       (SELECT count(*) FROM model.fact_sales) AS rows_loaded,
       (SELECT count(*) FROM stg.quarantine) AS rows_quarantined
FROM stg.sales;
