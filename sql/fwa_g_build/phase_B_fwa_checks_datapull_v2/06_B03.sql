-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql
-- =====================================================================
-- 2. POLICY SIDE : P-1 issuance row, P-3 STP/NSTP, P-4 city
-- =====================================================================




-- CHECK_ID: FWA-G-B03 | P-1 + P-3: what row did policy_v0 keep, and STP/NSTP values (claim-linked terms)
-- sources : ga.policy_v0
SELECT transaction_type, business_type, stp_nstp,
       COUNT(*) AS terms,
       COUNT_IF(referenced_by_pilot_claim) AS claim_linked_terms
FROM abhi_bi_platform_prod.ga.policy_v0
GROUP BY transaction_type, business_type, stp_nstp
ORDER BY terms DESC;
-- Read: P-1 is fine if transaction_type of the kept row is an issuance type (new business / renewal issue).
--       Any endorsement / cancellation type here = kept row is not the issuance row -> count it.
