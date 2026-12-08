-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql


-- %sql
-- FWA-G-D04 | T3b + §6.3: claims, labelled claims and positives per intimation month
-- sources : ga.fwa_g_node_claim, ga.fwa_g_label
-- run     : <date time>
SELECT DATE_TRUNC('MONTH', c.intimation_date) AS intimation_month,
       COUNT(*)                               AS claims,
       SUM(c.is_labelled)                     AS labelled,
       COUNT_IF(l.y = 1)                      AS positives,
       ROUND(100 * COUNT_IF(l.y = 1) / NULLIF(SUM(c.is_labelled), 0), 2) AS positive_pct,
       ROUND(100 * COUNT_IF(c.is_labelled = 1 AND c.dod IS NOT NULL) / NULLIF(SUM(c.is_labelled), 0), 2) AS labelled_with_dod_pct
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_label l ON c.claim_no = l.claim_no
GROUP BY 1 ORDER BY 1;
-- Read: no empty months inside the window; note the latest month with a reasonable number of labels.
