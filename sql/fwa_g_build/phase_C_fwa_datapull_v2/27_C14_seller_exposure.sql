-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql
-- =====================================================================
-- SIDE TABLES
-- =====================================================================


-- %sql
-- FWA-G-C14 | side: seller exposure (all issuance rows from 2022, incl. claim-free)
-- sources : ga.policy_v0
-- reuses  : fwa_datapull FWA-PULL-04 issued_in_pilot
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_seller_exposure
USING DELTA AS
SELECT agent_code AS seller_code,
       DATE_TRUNC('MONTH', issue_date) AS issue_month,
       business_type, new_channel, sub_channel,
       NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '') AS branch_code,
       COUNT(*) AS n_policy_terms_issued,
       SUM(TRY_CAST(number_of_members AS INT)) AS n_members_insured   -- from NOC number_of_members
FROM abhi_bi_platform_prod.ga.policy_v0
WHERE issued_in_pilot AND agent_code IS NOT NULL
GROUP BY 1, 2, 3, 4, 5, 6;
