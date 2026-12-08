-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C21-CHK | expect 288 rows = ids ; name fill
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       ROUND(100 * COUNT(branch_name) / COUNT(*), 2) AS branch_name_fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_node_branch;
