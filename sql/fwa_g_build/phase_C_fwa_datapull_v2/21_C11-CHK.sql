-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C11-CHK | orphans both sides ; one edge per (member, term)
SELECT COUNT(*) AS edges, COUNT(DISTINCT src, dst) AS distinct_pairs,
       COUNT_IF(m.id IS NULL) AS src_orphans
FROM abhi_bi_platform_prod.ga.fwa_g_edge_member_policy e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_member m ON e.src = m.id;
-- edges > distinct_pairs => policy_id spans >1 term in node table -> report, do not DISTINCT away.
