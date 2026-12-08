-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql
-- CHECK_ID: FWA-G-C03-CHK | Grain, fill, and health written before/after term start (labelled claims, by label)
WITH s AS (
    SELECT s.claim_no, s.discrepancy_label AS y, s.term_start, s.intimation_date, p.*
    FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s
    LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_member_profile_v0 p
      ON s.policy_id = p.policy_id AND s.member_code = p.member_code
)
SELECT y, COUNT(*) AS claims,
       COUNT_IF(member_code IS NOT NULL) AS member_found,
       ROUND(100 * COUNT(gender) / COUNT(*), 2) AS gender_fill_pct,
       COUNT_IF(gender_values > 1)              AS gender_conflicts,
       ROUND(100 * COUNT(NULLIF(pre_existing_disease, '')) / COUNT(*), 2) AS ped_fill_pct,
       COUNT_IF(health_first_version_ts IS NOT NULL AND CAST(health_first_version_ts AS DATE) <  term_start) AS health_before_term_start,
       COUNT_IF(health_first_version_ts IS NOT NULL AND CAST(health_first_version_ts AS DATE) >= intimation_date) AS health_after_intimation
FROM s GROUP BY y ORDER BY y;
--
