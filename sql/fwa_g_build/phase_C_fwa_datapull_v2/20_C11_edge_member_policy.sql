-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C11 | edge: Member -> PolicyTerm
-- sources : ga.member_v0, ga.fwa_g_node_policy_term
-- reuses  : fwa_datapull FWA-PULL-03 (is_proposer, is_payer, relationship_with_proposer)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_member_policy
USING DELTA AS
SELECT concat('Member:', m.member_code) AS src, t.id AS dst,
       'MEMBER_POLICY' AS edge_type, t.term_start AS event_date,
       m.relationship_with_proposer, m.is_proposer, m.is_payer
FROM abhi_bi_platform_prod.ga.member_v0 m
JOIN abhi_bi_platform_prod.ga.fwa_g_node_policy_term t ON m.policy_id = t.policy_id;
