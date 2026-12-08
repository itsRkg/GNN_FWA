-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C03 | node table: policy terms with >= 1 scoped claim (any issue year)
-- sources : ga.policy_v0, ga.claim_v0, ga.fwa_g_policy_city_v0
-- reuses  : fwa_datapull FWA-PULL-02 (issuance row: B03 showed all kept rows = transaction_type Policy)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_policy_term
USING DELTA AS
WITH t AS (
    SELECT DISTINCT policy_number, matched_policy_id AS policy_id,
           matched_term_start AS term_start, matched_term_end AS term_end
    FROM abhi_bi_platform_prod.ga.claim_v0
    WHERE matched_policy_id IS NOT NULL
),
p AS (
    SELECT policy_number, policy_id, term_start, term_end, issue_date, transaction_type,
           product_code, product_name, product_category, plan_code, plan_name, policy_variant,
           business_type, sum_insured, gross_premium, net_premium, number_of_members,
           policy_term, policy_num_renewal_years, family_type, pricing_zone,
           UPPER(TRIM(stp_nstp)) AS stp_nstp,
           new_channel, sub_channel, agent_code, advisor_code, branch_code,
           zonal_manager_code, regional_manager_code, area_manager_code, bm_code, current_rm_code,
           end_date_variants_for_same_start            -- audit
    FROM abhi_bi_platform_prod.ga.policy_v0
),
g AS (
    SELECT policy_id, policy_city AS customer_city, policy_state AS customer_state,
           distinct_member_cities                        -- audit
    FROM abhi_bi_platform_prod.ga.fwa_g_policy_city_v0
)
SELECT concat('PolicyTerm:', CAST(p.policy_id AS STRING), '|',
              CAST(p.term_start AS STRING), '|', CAST(p.term_end AS STRING)) AS id,
       p.*,
       g.customer_city, g.customer_state, g.distinct_member_cities
FROM t
JOIN p ON t.policy_number = p.policy_number AND t.policy_id = p.policy_id
      AND t.term_start = p.term_start AND t.term_end = p.term_end
LEFT JOIN g ON p.policy_id = g.policy_id;
