-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql




-- %sql
-- FWA-G-D07d | T11: seller exposure = issuance rows from 2022 ; every seller in salesperson nodes
SELECT (SELECT SUM(n_policy_terms_issued) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure)                      AS exposure_terms,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot)                               AS issuance_rows_from_2022,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot AND agent_code IS NULL)        AS rows_without_agent,
       (SELECT COUNT(DISTINCT e.seller_code) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure e
          LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.seller_code = s.code
         WHERE s.code IS NULL)                                                                                       AS sellers_missing_in_nodes,
       CASE WHEN (SELECT COUNT(DISTINCT e.seller_code) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure e
                    LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.seller_code = s.code
                   WHERE s.code IS NULL) > 0 THEN 'FAIL'
            WHEN (SELECT SUM(n_policy_terms_issued) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure)
               = (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot) THEN 'PASS'
            ELSE 'WARN' END AS t11_status;
-- Expected: 4,165,186 vs 4,165,195 -> WARN (gap = 9 rows with no agent_code; excluded by design).
