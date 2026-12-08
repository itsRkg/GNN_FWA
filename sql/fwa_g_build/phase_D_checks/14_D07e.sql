-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql




-- %sql
-- FWA-G-D07e | §6.2 join-path test: claim -> policy term -> agent -> (FLS -> reports_to), row counts only
SELECT COUNT(*)                         AS claims,
       COUNT(cp.dst)                    AS with_policy_term,
       COUNT(ps.dst)                    AS with_agent,
       COUNT(pf.dst)                    AS with_lowest_manager_level,
       COUNT(rt.dst)                    AS with_reports_to_parent
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy cp ON c.id = cp.src
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller ps ON cp.dst = ps.src
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy pf ON cp.dst = pf.src AND pf.edge_type LIKE 'POLICY_%'
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy rt ON pf.dst = rt.src AND rt.edge_type = 'REPORTS_TO';
-- claims > 432,140 => some lowest-level node has >1 parent (6 known); report the difference.
