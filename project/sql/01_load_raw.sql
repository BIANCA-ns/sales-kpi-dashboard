-- 01 | Load the raw exports exactly as received.
-- sales.csv is read as text on purpose: typing it here would hide the format problems we need to count.
CREATE SCHEMA IF NOT EXISTS raw;

CREATE OR REPLACE TABLE raw.sales           AS SELECT * FROM read_csv('data/raw/sales.csv', header = true, all_varchar = true);
CREATE OR REPLACE TABLE raw.targets         AS SELECT * FROM read_csv('data/raw/targets.csv', header = true);
CREATE OR REPLACE TABLE raw.people          AS SELECT * FROM read_csv('data/raw/people.csv', header = true);
CREATE OR REPLACE TABLE raw.products        AS SELECT * FROM read_csv('data/raw/products.csv', header = true);
CREATE OR REPLACE TABLE raw.customers       AS SELECT * FROM read_csv('data/raw/customers.csv', header = true);
CREATE OR REPLACE TABLE raw.regions         AS SELECT * FROM read_csv('data/raw/regions.csv', header = true);
CREATE OR REPLACE TABLE raw.finance_gl      AS SELECT * FROM read_csv('data/raw/finance_gl_monthly.csv', header = true);
CREATE OR REPLACE TABLE raw.manager_sheets  AS SELECT * FROM read_csv('data/raw/manager_sheets.csv', header = true);
CREATE OR REPLACE TABLE raw.access          AS SELECT * FROM read_csv('data/raw/user_region_access.csv', header = true);
CREATE OR REPLACE TABLE raw.holidays        AS SELECT * FROM read_csv('data/raw/us_federal_holidays.csv', header = true, quote = '"');
