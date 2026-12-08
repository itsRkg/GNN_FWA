-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C03-CHK | rows = ids ; terms in claim_v0 = rows
SELECT (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS rows,
       (SELECT COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS ids,
       (SELECT COUNT(DISTINCT matched_policy_id, matched_term_start, matched_term_end)
          FROM abhi_bi_platform_prod.ga.claim_v0 WHERE matched_policy_id IS NOT NULL) AS claim_linked_terms,
       (SELECT COUNT_IF(transaction_type IS NULL OR UPPER(TRIM(transaction_type)) <> 'POLICY')
          FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS non_issuance_rows;
