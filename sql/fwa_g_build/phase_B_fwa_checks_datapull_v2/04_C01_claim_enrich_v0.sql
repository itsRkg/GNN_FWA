-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- %sql
-- CHECK_ID: FWA-G-C01 | Claim enrichment from claims data mart (feature-mart columns)
-- sources : ga.claim_v0, gold.claims_data_mart
-- reuses  : FWA FEATURE MART.xlsx column list; fwa_datapull FWA-PULL-01A spine
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0
USING DELTA AS
WITH dm AS (
    SELECT
        NULLIF(TRIM(CAST(d.claim_id AS STRING)), '')        AS claim_id_s,
        NULLIF(UPPER(TRIM(CAST(d.claim_no AS STRING))), '') AS dm_claim_no,
        -- available_at = intimation
        d.admission_type, d.individual_family_floater, d.intermediary_category,
        d.benefit_name, d.claim_category AS dm_claim_category,
        d.hospital_caution_status, d.rohini_id, d.hospital_pin_code,
        d.insured_city, d.insured_state, d.policy_city, d.policy_pincode,
        d.gender AS dm_gender, d.relationship AS dm_relationship,
        d.room_catgeory_opted, d.bank_branch, d.bank_branch_code,
        d.uw_stp_nstp_n, d.policy_inception_date,
        d.expected_date_of_admission, d.pcs_code, d.pcs_description,
        -- available_at = final_bill
        d.date_of_discharge,
        d.total_claimed_amount,
        d.pkg_chrg_billed_amt, d.misc_chrg_billed_amt, d.invst_chrg_billed_amt,
        d.ot_charges_billed_amt, d.icu_charges_billed_amt, d.room_charges_billed_amt,
        d.ambulance_chrg_billed_amt, d.prof_fee_charg_billed_amt, d.med_cons_chrg_bil_amt,
        d.hospital_discount_amount,
        -- available_at = outcome (audit only, never a model input)
        d.total_approved_amount, d.actual_claim_status, d.claim_status AS dm_claim_status,
        d.repudiation_category, d.approved_date, d.claim_repudiation_date,
        d.finalclosuredate_date, d.lastaction_date,
        d.meta_load_ts AS dm_meta_load_ts
    FROM abhi_data_platform_prod.gold.claims_data_mart d
    INNER JOIN (SELECT DISTINCT TRIM(CAST(source_claim_id AS STRING)) AS k
                FROM abhi_bi_platform_prod.ga.claim_v0) ck
        ON TRIM(CAST(d.claim_id AS STRING)) = ck.k
    QUALIFY ROW_NUMBER() OVER (PARTITION BY TRIM(CAST(d.claim_id AS STRING))
                               ORDER BY d.meta_load_ts DESC NULLS LAST) = 1
)
SELECT
    c.claim_no,
    c.source_claim_id,
    dm.dm_claim_no IS NOT NULL                     AS dm_matched,
    COALESCE(dm.dm_claim_no = c.claim_no, FALSE)   AS dm_claim_no_agrees,
    dm.* EXCEPT (claim_id_s, dm_claim_no)
FROM abhi_bi_platform_prod.ga.claim_v0 c
LEFT JOIN dm ON TRIM(CAST(c.source_claim_id AS STRING)) = dm.claim_id_s;
