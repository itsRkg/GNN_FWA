-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C23 | side: member BMI versions (member level: policy_id + customer_code)
-- sources : silver.dim_customer_health, ga.member_v0, ga.fwa_g_node_policy_term
-- reuses  : user's bmi_data logic (fact_policy_membership is_member -> dim_customer_health on
--           customer_code + policy_id). member_v0 is already the is_member roster, so no 3rd join.
--           Kept ALL versions (not just meta_is_current) so timing can be checked, like C15.
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_bmi_versions
USING DELTA AS
WITH keys AS (
    SELECT DISTINCT m.member_code, t.policy_id
    FROM abhi_bi_platform_prod.ga.member_v0 m
    JOIN abhi_bi_platform_prod.ga.fwa_g_node_policy_term t ON m.policy_id = t.policy_id
)
SELECT k.member_code, k.policy_id,
       TRY_CAST(h.bmi AS DOUBLE) AS bmi,
       h.meta_load_ts AS updated_at,
       h.meta_is_current
FROM abhi_data_platform_prod.silver.dim_customer_health h
JOIN keys k
  ON TRY_CAST(h.policy_id AS BIGINT) = k.policy_id
 AND NULLIF(UPPER(TRIM(CAST(h.customer_code AS STRING))), '') = k.member_code
WHERE h.bmi IS NOT NULL;
