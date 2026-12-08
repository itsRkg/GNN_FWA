-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C13-CHK
SELECT COUNT(*) AS edges, COUNT(DISTINCT src) AS later_claims,
       COUNT_IF(src = dst) AS self_loops
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay;
