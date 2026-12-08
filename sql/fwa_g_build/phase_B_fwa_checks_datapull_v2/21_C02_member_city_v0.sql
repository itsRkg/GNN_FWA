-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- %sql
-- CHECK_ID: FWA-G-C02 | Member city/state: one row per (policy_id, member_code)
-- sources : ga.member_v0, ga.claim_v0, silver.dim_customer_address
-- reuses  : member roster logic from FWA-G-C03 (member_code = customer_code)
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_city_v0
USING DELTA AS
WITH roster AS (
    SELECT DISTINCT m.policy_id,
           NULLIF(UPPER(TRIM(CAST(m.member_code AS STRING))), '') AS member_code
    FROM abhi_bi_platform_prod.ga.member_v0 m
    INNER JOIN (SELECT DISTINCT matched_policy_id AS policy_id
                FROM abhi_bi_platform_prod.ga.claim_v0
                WHERE matched_policy_id IS NOT NULL) t
        ON m.policy_id = t.policy_id
),
addr AS (
    SELECT NULLIF(UPPER(TRIM(CAST(customer_code AS STRING))), '') AS customer_code,
           NULLIF(LOWER(TRIM(state_name)), '')                     AS state_name,
           NULLIF(LOWER(TRIM(city_name)), '')                      AS city_name
    FROM abhi_data_platform_prod.silver.dim_customer_address
    WHERE meta_is_current = TRUE
      AND meta_effective_edate IS NULL
),
addr_cust AS (
    SELECT customer_code,
           CASE WHEN COUNT(DISTINCT city_name)  = 1 THEN MAX(city_name)  END AS customer_city,
           CASE WHEN COUNT(DISTINCT state_name) = 1 THEN MAX(state_name) END AS customer_state,
           COUNT(DISTINCT city_name) AS city_values,      -- audit
           COUNT(*)                  AS addr_rows         -- audit
    FROM addr
    WHERE customer_code IS NOT NULL
    GROUP BY customer_code
)
SELECT r.policy_id,
       r.member_code,
       a.customer_city,              -- available_at = current address (not issuance-stamped)
       a.customer_state,
       COALESCE(a.city_values, 0) AS city_values,
       COALESCE(a.addr_rows, 0)   AS addr_rows,
       a.customer_code IS NOT NULL AS address_found
FROM roster r
LEFT JOIN addr_cust a ON r.member_code = a.customer_code;
