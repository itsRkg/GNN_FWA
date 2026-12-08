-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql




-- %sql
-- FWA-G-D05 | T4: every claim has exactly 1 member, 1 policy term, 1 hospital edge
-- sources : ga.fwa_g_node_claim + claim edges
-- run     : <date time>
WITH cm AS (SELECT src, COUNT(*) AS n FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member   GROUP BY src),
     cp AS (SELECT src, COUNT(*) AS n FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy   GROUP BY src),
     ch AS (SELECT src, COUNT(*) AS n FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital GROUP BY src)
SELECT 'member' AS edge,
       COUNT_IF(cm.n IS NULL) AS claims_with_0, COUNT_IF(cm.n = 1) AS claims_with_1, COUNT_IF(cm.n > 1) AS claims_with_gt1
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c LEFT JOIN cm ON c.id = cm.src
UNION ALL
SELECT 'policy_term', COUNT_IF(cp.n IS NULL), COUNT_IF(cp.n = 1), COUNT_IF(cp.n > 1)
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c LEFT JOIN cp ON c.id = cp.src
UNION ALL
SELECT 'hospital', COUNT_IF(ch.n IS NULL), COUNT_IF(ch.n = 1), COUNT_IF(ch.n > 1)
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c LEFT JOIN ch ON c.id = ch.src;
-- Expected: member 0-edge = 3, policy 0-edge = 204, hospital 0-edge = 33, all >1 = 0.
-- Status: >1 anywhere = FAIL ; 0-edge only = WARN (report counts, labelled share in D05b).
