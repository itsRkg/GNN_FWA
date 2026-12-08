-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- CHECK_ID: FWA-G-B02b | Are Claimtab estimate and claim amount the same value? (Phase 3 showed identical fill + 1,814 non-positive)
SELECT COUNT(*) AS labelled_claims,
       COUNT_IF(TRY_CAST(c.estimate_amount_raw AS DOUBLE) = TRY_CAST(c.claim_amount_raw AS DOUBLE)) AS estimate_equals_claim_amt,
       COUNT_IF(TRY_CAST(c.claim_amount_raw AS DOUBLE) = CAST(e.total_claimed_amount AS DOUBLE))    AS claim_amt_equals_dm_total_claimed
FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s
JOIN abhi_bi_platform_prod.ga.claim_v0 c ON s.claim_no = c.claim_no
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0 e ON s.claim_no = e.claim_no;
