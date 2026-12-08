-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- CHECK_ID: FWA-G-C01-CHK | One row per claim + match rate
SELECT COUNT(*) AS rows, COUNT(DISTINCT claim_no) AS claims,
       COUNT_IF(dm_matched) AS dm_matched, COUNT_IF(dm_matched AND NOT dm_claim_no_agrees) AS claim_no_disagree
FROM abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0;
-- Expect rows = claims = 432,140
