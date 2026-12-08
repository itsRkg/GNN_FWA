-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- %sql
-- CHECK_ID: FWA-G-B06 | Fill per level per sheet (issued terms from 2022)
WITH t AS (
    SELECT CASE WHEN UPPER(TRIM(sub_channel)) = 'AXIS BANK BB' THEN 'AXIS_BB'
                WHEN UPPER(TRIM(sub_channel)) = 'HDFC BB'      THEN 'HDFC_BB'
                WHEN UPPER(TRIM(new_channel)) IN ('AGENCY', 'AGENCY PARTNERS') THEN 'AGENCY'
                WHEN UPPER(TRIM(new_channel)) = 'PRIVATE BANKS' THEN 'PRIVATE_BANK'
                ELSE 'CHANNEL_ONLY' END AS sheet,
           agent_code, zonal_manager_code, regional_manager_code, area_manager_code, bm_code, current_rm_code
    FROM abhi_bi_platform_prod.ga.agent_v0
    WHERE issued_in_pilot
),
long AS (
    SELECT sheet, stack(5,
        'zonal_manager_code',    NULLIF(UPPER(TRIM(CAST(zonal_manager_code AS STRING))), ''),
        'regional_manager_code', NULLIF(UPPER(TRIM(CAST(regional_manager_code AS STRING))), ''),
        'area_manager_code',     NULLIF(UPPER(TRIM(CAST(area_manager_code AS STRING))), ''),
        'bm_code',               NULLIF(UPPER(TRIM(CAST(bm_code AS STRING))), ''),
        'current_rm_code',       NULLIF(UPPER(TRIM(CAST(current_rm_code AS STRING))), '')) AS (code_column, code)
    FROM t
)
SELECT m.sheet, m.level_rank, m.role, m.code_column,
       COUNT(*) AS issued_terms,
       ROUND(100 * COUNT(l.code) / COUNT(*), 2) AS fill_pct,
       COUNT(DISTINCT l.code) AS distinct_codes
FROM long l
JOIN abhi_bi_platform_prod.ga.fwa_g_hierarchy_column_map m
  ON l.sheet = m.sheet AND l.code_column = m.code_column
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2;
