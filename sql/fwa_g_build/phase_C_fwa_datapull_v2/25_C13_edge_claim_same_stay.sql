-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C13 | edge: Claim (later) -> Claim (earlier), same member + hospital_code + doa
-- sources : ga.fwa_g_node_claim
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay
USING DELTA AS
WITH c AS (
    SELECT id, member_code, hospital_code, doa, intimation_date,
           LAG(id) OVER (PARTITION BY member_code, hospital_code, doa
                         ORDER BY intimation_date, claim_no) AS prev_id
    FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
    WHERE member_code IS NOT NULL AND hospital_code IS NOT NULL AND doa IS NOT NULL
)
SELECT id AS src, prev_id AS dst, 'CLAIM_SAME_STAY' AS edge_type, intimation_date AS event_date
FROM c WHERE prev_id IS NOT NULL;
-- Links each claim to the immediately previous claim of the same stay (chain, not all pairs).
