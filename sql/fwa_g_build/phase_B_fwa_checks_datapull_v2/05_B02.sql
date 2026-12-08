-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- %sql
-- CHECK_ID: FWA-G-B02 | C-2 amounts: fill and non-positive share by label (labelled scope)
-- sources : ga.fwa_g_claim_enrich_v0, ga.claim_v0, ga.fwa_scope_claim_v1
WITH base AS (
    SELECT s.discrepancy_label AS y,
           TRY_CAST(c.estimate_amount_raw AS DOUBLE) AS estimate_amt_claimtab,
           TRY_CAST(c.claim_amount_raw    AS DOUBLE) AS claim_amt_claimtab,
           CAST(e.total_claimed_amount  AS DOUBLE)   AS total_claimed_amount,
           CAST(e.total_approved_amount AS DOUBLE)   AS total_approved_amount,
           CAST(e.room_charges_billed_amt AS DOUBLE) AS room_charges_billed_amt,
           CAST(e.misc_chrg_billed_amt  AS DOUBLE)   AS misc_chrg_billed_amt,
           CAST(e.invst_chrg_billed_amt AS DOUBLE)   AS invst_chrg_billed_amt,
           CAST(e.prof_fee_charg_billed_amt AS DOUBLE) AS prof_fee_charg_billed_amt
    FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s
    JOIN abhi_bi_platform_prod.ga.claim_v0 c ON s.claim_no = c.claim_no
    LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0 e ON s.claim_no = e.claim_no
),
long AS (
    SELECT y, stack(8,
        'estimate_amt_claimtab', estimate_amt_claimtab,
        'claim_amt_claimtab',    claim_amt_claimtab,
        'total_claimed_amount',  total_claimed_amount,
        'total_approved_amount', total_approved_amount,
        'room_charges_billed_amt', room_charges_billed_amt,
        'misc_chrg_billed_amt',  misc_chrg_billed_amt,
        'invst_chrg_billed_amt', invst_chrg_billed_amt,
        'prof_fee_charg_billed_amt', prof_fee_charg_billed_amt) AS (amount_col, v)
    FROM base
)
SELECT amount_col, y, COUNT(*) AS claims,
       ROUND(100 * COUNT(v) / COUNT(*), 2)                     AS fill_pct,
       ROUND(100 * COUNT_IF(v <= 0) / NULLIF(COUNT(v), 0), 2)   AS nonpositive_pct_of_filled
FROM long GROUP BY amount_col, y ORDER BY amount_col, y;
