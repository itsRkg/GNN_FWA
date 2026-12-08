-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql




-- %sql
-- CHECK_ID: FWA-G-B04 | dim_customer_address: rows per customer_code (does the filter give 1 row?)
-- sources : silver.dim_customer_address
WITH addr AS (
    SELECT NULLIF(UPPER(TRIM(CAST(customer_code AS STRING))), '') AS customer_code,
           NULLIF(LOWER(TRIM(state_name)), '')                     AS state_name,
           NULLIF(LOWER(TRIM(city_name)), '')                      AS city_name
    FROM abhi_data_platform_prod.silver.dim_customer_address
    WHERE meta_is_current = TRUE
      AND meta_effective_edate IS NULL
),
per_cust AS (
    SELECT customer_code,
           COUNT(*)                  AS addr_rows,
           COUNT(DISTINCT city_name) AS city_values
    FROM addr GROUP BY customer_code
)
SELECT COUNT(*)                     AS customers,
       COUNT_IF(customer_code IS NULL) AS null_customer_code,
       COUNT_IF(addr_rows > 1)      AS customers_with_multi_rows,
       COUNT_IF(city_values > 1)    AS customers_with_multi_city,
       COUNT_IF(city_values = 0)    AS customers_with_no_city
FROM per_cust;
-- Read: multi_rows > 0 but multi_city ~0 -> duplicates are harmless (same city).
--       multi_city > 0 -> C02 keeps city NULL for those and flags them (no guessing).
