-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C12 | edge: PolicyTerm -> SalesPerson (agent)
-- sources : ga.fwa_g_node_policy_term
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller
USING DELTA AS
SELECT id AS src, concat('SalesPerson:', agent_code) AS dst,
       'POLICY_SELLER' AS edge_type, issue_date AS event_date,
       'AGENT' AS seller_role
FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
WHERE agent_code IS NOT NULL;
