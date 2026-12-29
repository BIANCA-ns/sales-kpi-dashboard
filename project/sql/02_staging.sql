-- 02 | Clean the sales lines. Grain in: one exported row. Grain out: one sale line (sale_id).
CREATE SCHEMA IF NOT EXISTS stg;

CREATE OR REPLACE TABLE stg.sales_typed AS
SELECT
    sale_id,
    order_id,
    -- The West export writes MM/DD/YYYY; the others use ISO dates.
    CAST(COALESCE(try_strptime(sale_date, '%Y-%m-%d'), try_strptime(sale_date, '%m/%d/%Y')) AS DATE) AS sale_date,
    salesperson_id,
    NULLIF(trim(customer_id), '')                                   AS customer_id,
    product_id,
    CAST(quantity AS INTEGER)                                       AS quantity,
    CAST(NULLIF(trim(net_amount), '') AS DECIMAL(14, 2))            AS net_amount,
    upper(left(trim(status), 1)) || lower(substr(trim(status), 2))  AS status,
    CAST(exported_at AS TIMESTAMP)                                  AS exported_at,
    row_number() OVER (PARTITION BY sale_id ORDER BY CAST(exported_at AS TIMESTAMP) DESC) AS version_rank
FROM raw.sales;

-- Lines that cannot be valued never reach the dashboard; they are listed for Sales Ops to fix.
CREATE OR REPLACE TABLE stg.quarantine AS
SELECT * EXCLUDE (version_rank), 'Missing net_amount' AS reason
FROM stg.sales_typed
WHERE version_rank = 1 AND net_amount IS NULL;

-- The latest export of each line wins (an order can move from Pending to Completed).
CREATE OR REPLACE TABLE stg.sales AS
SELECT * EXCLUDE (version_rank)
FROM stg.sales_typed
WHERE version_rank = 1 AND net_amount IS NOT NULL;
