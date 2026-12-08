-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C15-CHK
SELECT COUNT(*) AS version_rows,
       COUNT(DISTINCT member_code, policy_id) AS member_terms,
       COUNT_IF(meta_is_current) AS current_rows,
       ROUND(100 * COUNT(pre_existing_disease) / COUNT(*), 2) AS ped_fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_member_health_versions;
