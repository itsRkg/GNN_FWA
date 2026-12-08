-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C01-CHK | expect 64,374 rows = distinct; y1 = 27,864; y0 = 36,510
SELECT COUNT(*) AS rows, COUNT(DISTINCT claim_no) AS claims,
       COUNT_IF(y = 1) AS y1, COUNT_IF(y = 0) AS y0, COUNT_IF(y NOT IN (0, 1) OR y IS NULL) AS bad_y
FROM abhi_bi_platform_prod.ga.fwa_g_label;
