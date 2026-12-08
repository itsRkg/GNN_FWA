-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C15 | side: member health versions (PED / chronic - kept, low fill, modelling later)
-- sources : silver.dim_customer_health, ga.fwa_g_node_member, ga.fwa_g_node_policy_term
-- reuses  : fwa_checks_datapull_v2 FWA-G-C03 (customer_code, meta_load_ts confirmed)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_health_versions
USING DELTA AS
WITH keys AS (
    SELECT DISTINCT m.member_code, t.policy_id
    FROM abhi_bi_platform_prod.ga.member_v0 m
    JOIN abhi_bi_platform_prod.ga.fwa_g_node_policy_term t ON m.policy_id = t.policy_id
)
SELECT k.member_code,
       k.policy_id,
       NULLIF(TRIM(h.pre_existing_disease), '')  AS pre_existing_disease,
       NULLIF(TRIM(h.chronic_disease_type), '')  AS chronic_disease_type,
       h.meta_load_ts                             AS updated_at,      -- as stored
       h.meta_is_current,
       'silver.dim_customer_health'               AS source_table
FROM abhi_data_platform_prod.silver.dim_customer_health h
JOIN keys k
  ON TRY_CAST(h.policy_id AS BIGINT) = k.policy_id
 AND NULLIF(UPPER(TRIM(CAST(h.customer_code AS STRING))), '') = k.member_code;
-- BMI / height / weight / smoking columns: not confirmed yet -> ASK (do not guess names).
