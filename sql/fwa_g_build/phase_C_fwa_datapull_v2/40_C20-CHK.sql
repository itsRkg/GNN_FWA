-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C20-CHK | counts + orphans + same child reporting to >1 parent
SELECT e.edge_type, COUNT(*) AS edges,
       COUNT_IF(m.id IS NULL) AS dst_orphans,
       COUNT(DISTINCT e.src) AS distinct_src
FROM abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_manager m ON e.dst = m.id
GROUP BY e.edge_type ORDER BY e.edge_type;
-- REPORTS_TO: edges > distinct_src => some children have >1 parent (report, keep all)
