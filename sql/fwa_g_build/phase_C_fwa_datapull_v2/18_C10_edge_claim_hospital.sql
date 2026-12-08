-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C10 | edge: Claim -> Hospital
-- sources : ga.fwa_g_node_claim
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital
USING DELTA AS
SELECT id AS src, concat('Hospital:', hospital_code) AS dst,
       'CLAIM_HOSPITAL' AS edge_type, intimation_date AS event_date
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
WHERE hospital_code IS NOT NULL;
