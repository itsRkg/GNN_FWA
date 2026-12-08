-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C10-CHK
SELECT COUNT(*) AS edges, COUNT_IF(h.id IS NULL) AS dst_orphans
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_hospital h ON e.dst = h.id;
