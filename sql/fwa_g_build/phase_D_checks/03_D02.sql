-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql


-- %sql
-- FWA-G-D02 | T2: orphans - every edge src and dst exists in its node table
-- sources : all fwa_g_edge_* + node tables
-- window  : n/a
-- reuses  : C08..C22 -CHK cells (combined, both ends)
-- run     : <date time>
WITH e AS (
          SELECT 'claim_member' AS edge, src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member
UNION ALL SELECT 'claim_policy',   src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy
UNION ALL SELECT 'claim_hospital', src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital
UNION ALL SELECT 'member_policy',  src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_member_policy
UNION ALL SELECT 'policy_seller',  src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller
UNION ALL SELECT 'policy_branch',  src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_branch
UNION ALL SELECT 'claim_same_stay',src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay
UNION ALL SELECT CASE WHEN edge_type = 'REPORTS_TO' THEN 'reports_to' ELSE 'policy_manager' END, src, dst
          FROM abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy
),
n AS (   -- all node ids in one place
          SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_member
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_hospital
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_salesperson
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_manager
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_branch
)
SELECT e.edge, COUNT(*) AS edges,
       COUNT_IF(ns.id IS NULL) AS src_orphans,
       COUNT_IF(nd.id IS NULL) AS dst_orphans,
       CASE WHEN COUNT_IF(ns.id IS NULL) + COUNT_IF(nd.id IS NULL) = 0 THEN 'PASS' ELSE 'FAIL' END AS t2_status
FROM e
LEFT JOIN n ns ON e.src = ns.id
LEFT JOIN n nd ON e.dst = nd.id
GROUP BY e.edge ORDER BY e.edge;
-- Expected: claim_member dst_orphans = 174 (FAIL) -> fix with FWA-G-D02b below, then re-run D02.
