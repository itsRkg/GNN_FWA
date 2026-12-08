-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql




-- %sql
-- CHECK_ID: FWA-G-B07 | At issuance or current? Does a child code show >1 parent code across issue dates?
WITH t AS (
    SELECT CASE WHEN UPPER(TRIM(sub_channel)) = 'AXIS BANK BB' THEN 'AXIS_BB'
                WHEN UPPER(TRIM(sub_channel)) = 'HDFC BB'      THEN 'HDFC_BB'
                WHEN UPPER(TRIM(new_channel)) IN ('AGENCY', 'AGENCY PARTNERS') THEN 'AGENCY'
                WHEN UPPER(TRIM(new_channel)) = 'PRIVATE BANKS' THEN 'PRIVATE_BANK' END AS sheet,
           NULLIF(UPPER(TRIM(CAST(zonal_manager_code AS STRING))), '')    AS zm,
           NULLIF(UPPER(TRIM(CAST(regional_manager_code AS STRING))), '') AS rm,
           NULLIF(UPPER(TRIM(CAST(area_manager_code AS STRING))), '')     AS am,
           NULLIF(UPPER(TRIM(CAST(bm_code AS STRING))), '')               AS bm,
           NULLIF(UPPER(TRIM(CAST(current_rm_code AS STRING))), '')       AS fls
    FROM abhi_bi_platform_prod.ga.agent_v0
    WHERE issued_in_pilot
),
pairs AS (
    SELECT sheet, 'FLS->next' AS link, fls AS child, CASE WHEN sheet = 'AGENCY' THEN bm ELSE am END AS parent FROM t WHERE fls IS NOT NULL
    UNION ALL SELECT sheet, 'BM->AM', bm, am FROM t WHERE sheet = 'AGENCY' AND bm IS NOT NULL
    UNION ALL SELECT sheet, 'AM->RM', am, rm FROM t WHERE sheet IS NOT NULL AND am IS NOT NULL
    UNION ALL SELECT sheet, 'RM->ZM', rm, zm FROM t WHERE sheet = 'AGENCY' AND rm IS NOT NULL
),
per_child AS (
    SELECT sheet, link, child, COUNT(DISTINCT parent) AS parents
    FROM pairs WHERE parent IS NOT NULL GROUP BY 1, 2, 3
)
SELECT sheet, link, COUNT(*) AS child_codes,
       COUNT_IF(parents > 1) AS child_codes_with_multiple_parents,
       ROUND(100 * COUNT_IF(parents > 1) / COUNT(*), 2) AS pct_multiple_parents
FROM per_child GROUP BY 1, 2 ORDER BY 1, 2;
-- Read: clearly > 0 -> hierarchy stamped at issuance (good). ~0 -> likely today's mapping (Phase 3 ASK Q10).
-- STOP POINT: share C04 + B06 + B07 with Risheek before building reports_to edges / manager nodes.
