-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C05-CHK
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       ROUND(100 * COUNT(rohini) / COUNT(*), 2) AS rohini_fill_pct,
       ROUND(100 * COUNT(city) / COUNT(*), 2) AS city_fill_pct,
       COUNT_IF(rohini_values > 1) AS codes_with_multi_rohini
FROM abhi_bi_platform_prod.ga.fwa_g_node_hospital;
