-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql
-- =====================================================================
-- EDGES (check orphans after each)
-- =====================================================================


-- %sql
-- FWA-G-C08 | edge: Claim -> Member
-- sources : ga.fwa_g_node_claim
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_claim_member
USING DELTA AS
SELECT id AS src, concat('Member:', member_code) AS dst,
       'CLAIM_MEMBER' AS edge_type, intimation_date AS event_date
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
WHERE member_code IS NOT NULL;
