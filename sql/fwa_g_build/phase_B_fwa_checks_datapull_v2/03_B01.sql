-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.



 %sql
-- =====================================================================
-- 1. CLAIM SIDE : keep vw_claimtab spine, add claims_data_mart columns
-- =====================================================================


-- CHECK_ID: FWA-G-B01 | Claims data mart: join key and grain against claim_v0
-- sources : ga.claim_v0, ga.fwa_scope_claim_v1, gold.claims_data_mart [VERIFY name]
-- reuses  : new
WITH dm AS (
    SELECT NULLIF(TRIM(CAST(claim_id AS STRING)), '')            AS claim_id_s,
           NULLIF(UPPER(TRIM(CAST(claim_no AS STRING))), '')     AS claim_no
    FROM abhi_data_platform_prod.gold.claims_data_mart
),
by_id AS (SELECT claim_id_s, COUNT(*) AS n, COUNT(DISTINCT claim_no) AS nos FROM dm GROUP BY claim_id_s),
by_no AS (SELECT claim_no,   COUNT(*) AS n, COUNT(DISTINCT claim_id_s) AS ids FROM dm GROUP BY claim_no)
SELECT
    COUNT(*)                                              AS claims_in_claim_v0,
    COUNT_IF(i.claim_id_s IS NOT NULL)                    AS matched_on_claim_id,
    COUNT_IF(i.n > 1)                                     AS claim_id_with_multi_rows,
    COUNT_IF(i.nos > 1)                                   AS claim_id_with_multi_claim_no,
    COUNT_IF(n.claim_no IS NOT NULL)                      AS matched_on_claim_no,
    COUNT_IF(n.n > 1)                                     AS claim_no_with_multi_rows,
    COUNT_IF(n.ids > 1)                                   AS claim_no_with_multi_claim_id,
    COUNT_IF(s.claim_no IS NOT NULL)                      AS labelled_claims,
    COUNT_IF(s.claim_no IS NOT NULL AND i.claim_id_s IS NOT NULL) AS labelled_matched_on_claim_id
FROM abhi_bi_platform_prod.ga.claim_v0 c
LEFT JOIN by_id i ON TRIM(CAST(c.source_claim_id AS STRING)) = i.claim_id_s
LEFT JOIN by_no n ON c.claim_no = n.claim_no
LEFT JOIN abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s ON c.claim_no = s.claim_no;
-- Decide: if claim_id match >= claim_no match and multi_rows ~0 -> keep claim_id join in C01.
