-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C12-CHK
SELECT COUNT(*) AS edges, COUNT_IF(s.id IS NULL) AS dst_orphans,
       (SELECT COUNT_IF(agent_code IS NULL) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS terms_without_agent
FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.dst = s.id;
