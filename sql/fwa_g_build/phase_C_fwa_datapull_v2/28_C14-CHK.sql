-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C14-CHK | total = issued terms with agent ; every seller in salesperson nodes
SELECT (SELECT SUM(n_policy_terms_issued) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure) AS exposure_terms,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot AND agent_code IS NOT NULL) AS issued_terms_with_agent,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot AND agent_code IS NULL) AS issued_terms_no_agent,
       (SELECT COUNT(DISTINCT e.seller_code) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure e
          LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.seller_code = s.code
         WHERE s.code IS NULL) AS sellers_missing_in_nodes;
