-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C04-CHK | rows = ids ; fills
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       ROUND(100 * COUNT(gender) / COUNT(*), 2) AS gender_fill_pct,
       ROUND(100 * COUNT(customer_city) / COUNT(*), 2) AS city_fill_pct,
       COUNT_IF(member_dob_status = 'CONFLICT') AS dob_conflict,
       COUNT_IF(member_dob_status = 'MISSING') AS dob_missing
FROM abhi_bi_platform_prod.ga.fwa_g_node_member;
