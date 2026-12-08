-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql




-- %sql
-- FWA-G-C02-CHK | expect rows = ids = 432,140 ; labelled = 64,374
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids, SUM(is_labelled) AS labelled,
       COUNT_IF(dm_matched) AS dm_matched,
       COUNT_IF(claimed_amount_nonpositive) AS claimed_nonpositive,
       COUNT_IF(matched_policy_id IS NULL) AS no_policy_term,
       COUNT_IF(hospital_code IS NULL) AS no_hospital_code
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim;
