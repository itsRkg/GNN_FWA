-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C18-CHK | terms with each level, by sheet
SELECT sheet, level_rank, role, COUNT(DISTINCT term_id) AS terms, COUNT(DISTINCT code) AS codes,
       ROUND(100 * COUNT(name) / COUNT(*), 2) AS name_fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0
GROUP BY 1, 2, 3 ORDER BY 1, 2;
