-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C16 | T1 summary: row count vs distinct id for every node table + edge counts
SELECT 'fwa_g_node_claim' AS t, COUNT(*) AS rows, COUNT(DISTINCT id) AS ids FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
UNION ALL SELECT 'fwa_g_node_policy_term', COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
UNION ALL SELECT 'fwa_g_node_member',      COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_member
UNION ALL SELECT 'fwa_g_node_hospital',    COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_hospital
UNION ALL SELECT 'fwa_g_node_salesperson', COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_salesperson
UNION ALL SELECT 'fwa_g_node_branch',      COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_branch
UNION ALL SELECT 'fwa_g_edge_claim_member',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member
UNION ALL SELECT 'fwa_g_edge_claim_policy',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy
UNION ALL SELECT 'fwa_g_edge_claim_hospital', COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital
UNION ALL SELECT 'fwa_g_edge_member_policy',  COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_member_policy
UNION ALL SELECT 'fwa_g_edge_policy_seller',  COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller
UNION ALL SELECT 'fwa_g_edge_claim_same_stay',COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay
UNION ALL SELECT 'fwa_g_seller_exposure',     SUM(n_policy_terms_issued), NULL FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure
UNION ALL SELECT 'fwa_g_label',               COUNT(*), COUNT(DISTINCT claim_no) FROM abhi_bi_platform_prod.ga.fwa_g_label
UNION ALL SELECT 'fwa_g_member_health_versions', COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_member_health_versions;
