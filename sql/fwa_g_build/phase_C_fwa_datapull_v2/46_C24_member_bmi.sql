-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C24 | member-term BMI (one row per member + policy_id)
--   bmi_current  = MAX over current rows (same as user's query, but per member, not per policy)
--   bmi_first    = value on earliest version (closest to issuance)
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_bmi
USING DELTA AS
SELECT member_code, policy_id,
       MAX(CASE WHEN meta_is_current THEN bmi END)       AS bmi_current,
       MIN_BY(bmi, updated_at)                           AS bmi_first,
       MIN(updated_at)                                   AS bmi_first_ts,
       COUNT(DISTINCT bmi)                               AS bmi_values,     -- audit
       COUNT(*)                                          AS bmi_versions    -- audit
FROM abhi_bi_platform_prod.ga.fwa_g_member_bmi_versions
GROUP BY member_code, policy_id;
