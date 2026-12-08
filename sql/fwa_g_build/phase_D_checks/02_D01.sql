-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql




-- %sql
-- FWA-G-D01 | T1: one row per id in every node table + row count of every fwa_g table
-- sources : all fwa_g_node_* / fwa_g_edge_* / side tables
-- window  : n/a
-- reuses  : FWA-G-C16 (extended with manager node, hierarchy + branch edges, BMI)
-- run     : <date time>
WITH t AS (
          SELECT 'node' AS kind, 'fwa_g_node_claim' AS tbl, COUNT(*) AS rows, COUNT(DISTINCT id) AS ids FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
UNION ALL SELECT 'node', 'fwa_g_node_policy_term', COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
UNION ALL SELECT 'node', 'fwa_g_node_member',      COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_member
UNION ALL SELECT 'node', 'fwa_g_node_hospital',    COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_hospital
UNION ALL SELECT 'node', 'fwa_g_node_salesperson', COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_salesperson
UNION ALL SELECT 'node', 'fwa_g_node_manager',     COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_manager
UNION ALL SELECT 'node', 'fwa_g_node_branch',      COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_branch
UNION ALL SELECT 'edge', 'fwa_g_edge_claim_member',    COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member
UNION ALL SELECT 'edge', 'fwa_g_edge_claim_policy',    COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy
UNION ALL SELECT 'edge', 'fwa_g_edge_claim_hospital',  COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital
UNION ALL SELECT 'edge', 'fwa_g_edge_member_policy',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_member_policy
UNION ALL SELECT 'edge', 'fwa_g_edge_policy_seller',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller
UNION ALL SELECT 'edge', 'fwa_g_edge_hierarchy',       COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy
UNION ALL SELECT 'edge', 'fwa_g_edge_policy_branch',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_branch
UNION ALL SELECT 'edge', 'fwa_g_edge_claim_same_stay', COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay
UNION ALL SELECT 'side', 'fwa_g_label',                  COUNT(*), COUNT(DISTINCT claim_no) FROM abhi_bi_platform_prod.ga.fwa_g_label
UNION ALL SELECT 'side', 'fwa_g_seller_exposure',        COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure
UNION ALL SELECT 'side', 'fwa_g_member_health_versions', COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_member_health_versions
UNION ALL SELECT 'side', 'fwa_g_member_bmi',             COUNT(*), COUNT(DISTINCT member_code, policy_id) FROM abhi_bi_platform_prod.ga.fwa_g_member_bmi
UNION ALL SELECT 'side', 'fwa_g_member_city_v0',         COUNT(*), COUNT(DISTINCT policy_id, member_code) FROM abhi_bi_platform_prod.ga.fwa_g_member_city_v0
)
SELECT kind, tbl, rows, ids,
       CASE WHEN ids IS NULL THEN 'INFO'
            WHEN rows = ids  THEN 'PASS' ELSE 'FAIL' END AS t1_status
FROM t ORDER BY kind, tbl;
