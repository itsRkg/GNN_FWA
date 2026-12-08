-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C02 | node table: claims (all scoped claims, labelled or not)
-- sources : ga.claim_v0, ga.fwa_g_claim_enrich_v0, ga.fwa_phase3_scope_dq_v1, ga.fwa_g_label
-- window  : 2022-01-01 .. 2026-09-01
-- reuses  : fwa_datapull FWA-PULL-01A/01B ; fwa_checks_datapull_v2 FWA-G-C01 ; phase_3 FWA-P3-01 (age)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_claim
USING DELTA AS
WITH c AS (
    SELECT claim_no, source_claim_id, intimation_date,
           claim_term_start, claim_term_end, doa, dod, expected_doa, expected_dod,
           claim_category, treatment_type, network_status_raw,
           icd_level1, icd_level2, icd_block, icd_category, diagnosis,
           estimate_amount_raw, claim_amount_raw, claim_sum_insured_raw,
           hospital_code, rohini_claimtab_raw, policy_pincode_raw,
           member_code, matched_policy_id, matched_term_start, matched_term_end,
           claim_agent_code,                 -- audit
           term_match_status,                -- audit
           claim_source_rows_in_scope        -- audit
    FROM abhi_bi_platform_prod.ga.claim_v0
),
e AS (   -- claims data mart: approved / bill heads / outcome deliberately NOT selected
    SELECT claim_no,
           dm_matched,                                      -- audit
           admission_type, individual_family_floater, intermediary_category,
           benefit_name, dm_claim_category, hospital_caution_status,
           rohini_id, hospital_pin_code, insured_city, insured_state,
           dm_gender, dm_relationship, room_catgeory_opted,
           uw_stp_nstp_n, expected_date_of_admission, pcs_code, pcs_description,   -- intimation
           date_of_discharge,                                                      -- final_bill
           total_claimed_amount                                                    -- final_bill
    FROM abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0
),
a AS (   -- labelled claims only; NULL for unlabelled
    SELECT claim_no, patient_age_recorded, age_at_intimation_from_dob,
           age_candidate, age_source, age_disagreement_gt_1
    FROM abhi_bi_platform_prod.ga.fwa_phase3_scope_dq_v1
)
SELECT concat('Claim:', c.claim_no) AS id,
       c.*,
       e.* EXCEPT (claim_no),
       CAST(e.total_claimed_amount AS DOUBLE) <= 0 AS claimed_amount_nonpositive,  -- flag only, handle later
       a.* EXCEPT (claim_no),
       CASE WHEN l.claim_no IS NOT NULL THEN 1 ELSE 0 END AS is_labelled
FROM c
LEFT JOIN e ON c.claim_no = e.claim_no
LEFT JOIN a ON c.claim_no = a.claim_no
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_label l ON c.claim_no = l.claim_no;
