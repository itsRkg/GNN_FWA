-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql




-- %sql
-- FWA-G-D07c | T10: label integrity + positive share by source x intimation year
SELECT 'integrity' AS part, NULL AS selected_label_source, NULL AS intimation_year,
       COUNT(*) AS labelled, COUNT_IF(l.y = 1) AS positives,
       COUNT_IF(l.y NOT IN (0, 1) OR l.y IS NULL) AS bad_y,
       COUNT_IF(c.claim_no IS NULL) AS label_not_in_claim_nodes,
       CASE WHEN COUNT(*) = 64374 AND COUNT_IF(l.y NOT IN (0, 1) OR l.y IS NULL) = 0
             AND COUNT_IF(c.claim_no IS NULL) = 0 THEN 'PASS' ELSE 'FAIL' END AS t10_status
FROM abhi_bi_platform_prod.ga.fwa_g_label l
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_claim c ON l.claim_no = c.claim_no
UNION ALL
SELECT 'by_source_year', l.selected_label_source, CAST(YEAR(c.intimation_date) AS STRING),
       COUNT(*), COUNT_IF(l.y = 1), NULL, NULL,
       CAST(ROUND(100 * COUNT_IF(l.y = 1) / COUNT(*), 2) AS STRING)   -- positive_pct in status column
FROM abhi_bi_platform_prod.ga.fwa_g_label l
JOIN abhi_bi_platform_prod.ga.fwa_g_node_claim c ON l.claim_no = c.claim_no
GROUP BY l.selected_label_source, YEAR(c.intimation_date)
ORDER BY part, selected_label_source, intimation_year;
