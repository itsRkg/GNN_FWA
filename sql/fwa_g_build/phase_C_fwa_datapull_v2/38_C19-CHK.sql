-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C19-CHK
SELECT role, COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       ROUND(100 * COUNT(name) / COUNT(*), 2) AS name_fill_pct,
       COUNT_IF(name_values > 1) AS codes_with_multi_names
FROM abhi_bi_platform_prod.ga.fwa_g_node_manager
GROUP BY role ORDER BY role;
