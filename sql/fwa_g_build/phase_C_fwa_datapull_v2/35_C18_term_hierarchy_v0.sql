-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C18 | long table: one row per (policy term, hierarchy level) per SHEET_CONFIGS
-- sources : ga.fwa_g_node_policy_term, ga.fwa_g_noc_names_v0, ga.fwa_g_hierarchy_column_map
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0
USING DELTA AS
WITH t AS (
    SELECT p.id AS term_id, p.policy_id, p.issue_date,
           CASE WHEN UPPER(TRIM(p.sub_channel)) = 'AXIS BANK BB' THEN 'AXIS_BB'
                WHEN UPPER(TRIM(p.sub_channel)) = 'HDFC BB'      THEN 'HDFC_BB'
                WHEN UPPER(TRIM(p.new_channel)) IN ('AGENCY', 'AGENCY PARTNERS') THEN 'AGENCY'
                WHEN UPPER(TRIM(p.new_channel)) = 'PRIVATE BANKS' THEN 'PRIVATE_BANK'
                ELSE 'CHANNEL_ONLY' END AS sheet,
           NULLIF(UPPER(TRIM(CAST(p.zonal_manager_code    AS STRING))), '') AS zonal_manager_code,
           NULLIF(UPPER(TRIM(CAST(p.regional_manager_code AS STRING))), '') AS regional_manager_code,
           NULLIF(UPPER(TRIM(CAST(p.area_manager_code     AS STRING))), '') AS area_manager_code,
           NULLIF(UPPER(TRIM(CAST(p.bm_code               AS STRING))), '') AS bm_code,
           NULLIF(UPPER(TRIM(CAST(p.current_rm_code       AS STRING))), '') AS current_rm_code,
           n.zonal_manager, n.regional_manager, n.area_manager, n.branch_manager, n.current_rm_name
    FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term p
    LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_noc_names_v0 n ON p.policy_id = n.policy_id
),
long AS (
    SELECT term_id, issue_date, sheet, s.code_column, s.code, s.name
    FROM t LATERAL VIEW stack(5,
        'zonal_manager_code',    zonal_manager_code,    zonal_manager,
        'regional_manager_code', regional_manager_code, regional_manager,
        'area_manager_code',     area_manager_code,     area_manager,
        'bm_code',               bm_code,               branch_manager,
        'current_rm_code',       current_rm_code,       current_rm_name) s AS code_column, code, name
)
SELECT l.term_id, l.issue_date, l.sheet, m.level_rank, m.role, l.code, l.name
FROM long l
JOIN abhi_bi_platform_prod.ga.fwa_g_hierarchy_column_map m
  ON l.sheet = m.sheet AND l.code_column = m.code_column
WHERE l.code IS NOT NULL;
-- CHANNEL_ONLY terms produce no rows (no person levels by design).
