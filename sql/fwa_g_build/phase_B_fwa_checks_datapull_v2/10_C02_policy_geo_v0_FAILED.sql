-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.
-- STATUS: FAILED on Databricks: [UNRESOLVED_COLUMN.WITH_SUGGESTION] A column, variable, or function parameter with name `policy_no` cannot be resolved. Did you mean one of the following? [`policy_type`, `city`, `policy_tenure`, `Cir
-- Superseded; kept for the record only. Do not re-run.

%sql


-- CHECK_ID: FWA-G-C02 | Policy-term geography: sourcing city (ssrs) + customer city/state/pincode (NOC)
-- sources : ga.policy_v0, gold.net_off_cancellation, policy_mart.vw_noc_ssrs
-- reuses  : FWA-PULL-02 normalisation (policy_number upper/trim, policy_id bigint, term dates)
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_policy_geo_v0
USING DELTA AS
WITH terms AS (
    SELECT policy_number, policy_id, term_start, term_end
    FROM abhi_bi_platform_prod.ga.policy_v0
),
noc AS (
    SELECT NULLIF(UPPER(TRIM(CAST(n.policy_number AS STRING))), '') AS policy_number,
           TRY_CAST(n.policy_id AS BIGINT)         AS policy_id,
           TRY_CAST(n.policy_start_date AS DATE)   AS term_start,
           TRY_CAST(n.policy_end_date AS DATE)     AS term_end,
           NULLIF(UPPER(TRIM(n.permanent_city_name)), '')   AS cust_city,
           NULLIF(UPPER(TRIM(n.permanent_state_name)), '')  AS cust_state,
           NULLIF(TRIM(CAST(n.permanent_postal_code AS STRING)), '') AS cust_pincode
    FROM abhi_data_platform_prod.gold.net_off_cancellation n
    WHERE UPPER(TRIM(n.business_category)) = 'RETAIL BUSINESS'
),
noc_term AS (
    SELECT policy_number, policy_id, term_start, term_end,
           CASE WHEN COUNT(DISTINCT cust_city) = 1    THEN MAX(cust_city) END    AS customer_city,
           CASE WHEN COUNT(DISTINCT cust_state) = 1   THEN MAX(cust_state) END   AS customer_state,
           CASE WHEN COUNT(DISTINCT cust_pincode) = 1 THEN MAX(cust_pincode) END AS customer_pincode,
           COUNT(DISTINCT cust_city) AS customer_city_values
    FROM noc GROUP BY 1, 2, 3, 4
),
ssrs AS (
    SELECT NULLIF(UPPER(TRIM(CAST(POLICY_NUMBER AS STRING))), '') AS policy_number,
           CASE WHEN COUNT(DISTINCT NULLIF(UPPER(TRIM(city)), '')) = 1
                THEN MAX(NULLIF(UPPER(TRIM(city)), '')) END AS ssrs_city,
           COUNT(DISTINCT NULLIF(UPPER(TRIM(city)), '')) AS ssrs_city_values
    FROM abhi_bi_platform_prod.policy_mart.vw_noc_ssrs
    GROUP BY 1
)
SELECT t.*,
       s.ssrs_city,                 -- available_at = issuance; meaning pending B04 (sourcing vs customer)
       s.ssrs_city_values,          -- audit
       n.customer_city, n.customer_state, n.customer_pincode,  -- available_at = issuance
       n.customer_city_values       -- audit
FROM terms t
LEFT JOIN noc_term n
  ON t.policy_number = n.policy_number AND t.policy_id = n.policy_id
 AND t.term_start = n.term_start AND t.term_end = n.term_end
LEFT JOIN ssrs s ON t.policy_number = s.policy_number;
