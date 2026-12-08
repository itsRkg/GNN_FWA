-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C08-CHK | orphans
SELECT COUNT(*) AS edges,
       COUNT_IF(m.id IS NULL) AS dst_orphans,
       COUNT(DISTINCT e.src) AS claims_with_edge
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_member m ON e.dst = m.id;
-- dst_orphans > 0 = members of claims whose term did not resolve (not on roster). Report count.
