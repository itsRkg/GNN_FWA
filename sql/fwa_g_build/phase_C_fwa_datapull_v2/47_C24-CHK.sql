-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql


-- %sql
-- FWA-G-C24-CHK | grain, fill, range, timing vs claim (labelled claims, by label)
WITH s AS (
    SELECT l.y, c.intimation_date, c.claim_term_start, b.*
    FROM abhi_bi_platform_prod.ga.fwa_g_label l
    JOIN abhi_bi_platform_prod.ga.fwa_g_node_claim c ON l.claim_no = c.claim_no
    LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_member_bmi b
      ON c.matched_policy_id = b.policy_id AND c.member_code = b.member_code
)
SELECT y, COUNT(*) AS claims,
       ROUND(100 * COUNT(bmi_current) / COUNT(*), 2)                      AS bmi_fill_pct,
       COUNT_IF(bmi_current < 10 OR bmi_current > 70)                      AS bmi_out_of_range,
       COUNT_IF(bmi_values > 1)                                            AS bmi_changed_across_versions,
       COUNT_IF(CAST(bmi_first_ts AS DATE) <  claim_term_start)            AS bmi_written_before_term,
       COUNT_IF(CAST(bmi_first_ts AS DATE) >= intimation_date)             AS bmi_written_after_intimation,
       ROUND(PERCENTILE(bmi_current, 0.5), 1)                              AS bmi_median
FROM s GROUP BY y ORDER BY y;
-- Separate grain check:
-- SELECT COUNT(*), COUNT(DISTINCT member_code, policy_id) FROM abhi_bi_platform_prod.ga.fwa_g_member_bmi;
