-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C09-CHK
SELECT COUNT(*) AS edges, COUNT_IF(p.id IS NULL) AS dst_orphans
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_policy_term p ON e.dst = p.id;
