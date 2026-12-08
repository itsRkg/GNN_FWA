-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C09 | edge: Claim -> PolicyTerm
-- sources : ga.fwa_g_node_claim
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy
USING DELTA AS
SELECT id AS src,
       concat('PolicyTerm:', CAST(matched_policy_id AS STRING), '|',
              CAST(matched_term_start AS STRING), '|', CAST(matched_term_end AS STRING)) AS dst,
       'CLAIM_POLICY' AS edge_type, intimation_date AS event_date, term_match_status
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
WHERE matched_policy_id IS NOT NULL;
