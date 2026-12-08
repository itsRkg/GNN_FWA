-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C17 | side: NOC names per claim-linked term (issuance row only)
-- sources : gold.net_off_cancellation, ga.fwa_g_node_policy_term
-- reuses  : B03 (kept row = transaction_type 'Policy')
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_noc_names_v0
USING DELTA AS
WITH n AS (
    SELECT TRY_CAST(n.policy_id AS BIGINT) AS policy_id,
           NULLIF(UPPER(TRIM(CAST(n.branch_code AS STRING))), '')  AS branch_code,
           NULLIF(TRIM(n.branch_name), '')                         AS branch_name,
           NULLIF(TRIM(n.zonal_manager), '')                       AS zonal_manager,
           NULLIF(TRIM(n.regional_manager), '')                    AS regional_manager,
           NULLIF(TRIM(n.area_manager), '')                        AS area_manager,
           NULLIF(TRIM(n.branch_manager), '')                      AS branch_manager,
           NULLIF(TRIM(n.current_rm_name), '')                     AS current_rm_name,
           NULLIF(TRIM(n.agent_name), '')                          AS agent_name
    FROM abhi_data_platform_prod.gold.net_off_cancellation n
    WHERE UPPER(TRIM(n.transaction_type)) = 'POLICY'
)
SELECT t.policy_id,
       MAX(n.branch_code) AS branch_code, MAX(n.branch_name) AS branch_name,
       MAX(n.zonal_manager) AS zonal_manager, MAX(n.regional_manager) AS regional_manager,
       MAX(n.area_manager) AS area_manager, MAX(n.branch_manager) AS branch_manager,
       MAX(n.current_rm_name) AS current_rm_name, MAX(n.agent_name) AS agent_name,
       COUNT(n.policy_id) AS noc_rows,                                   -- audit
       COUNT(DISTINCT n.branch_name) AS branch_name_values,              -- audit
       COUNT(DISTINCT n.current_rm_name) AS rm_name_values               -- audit
FROM (SELECT DISTINCT policy_id FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) t
LEFT JOIN n ON t.policy_id = n.policy_id
GROUP BY t.policy_id;
