-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C22 | edge: PolicyTerm -> Branch
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_policy_branch
USING DELTA AS
SELECT id AS src, concat('Branch:', NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '')) AS dst,
       'POLICY_BRANCH' AS edge_type, issue_date AS event_date
FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
WHERE NULLIF(TRIM(CAST(branch_code AS STRING)), '') IS NOT NULL;
