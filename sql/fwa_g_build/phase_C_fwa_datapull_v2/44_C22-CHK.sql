-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C22-CHK
SELECT COUNT(*) AS edges, COUNT_IF(b.id IS NULL) AS dst_orphans,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS terms
FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_branch e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_branch b ON e.dst = b.id;
