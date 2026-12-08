-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql
-- =====================================================================
-- 4. AGENT HIERARCHY : channel-wise map from SHEET_CONFIGS (stop point)
-- =====================================================================




-- CHECK_ID: FWA-G-B05 | Which channel rule does each issued term fall in? (overlap check)
-- sources : ga.agent_v0
SELECT new_channel, sub_channel,
       CASE WHEN UPPER(TRIM(new_channel)) IN ('AGENCY', 'AGENCY PARTNERS') THEN 1 ELSE 0 END
     + CASE WHEN UPPER(TRIM(sub_channel)) = 'AXIS BANK BB' THEN 1 ELSE 0 END
     + CASE WHEN UPPER(TRIM(sub_channel)) = 'HDFC BB' THEN 1 ELSE 0 END
     + CASE WHEN UPPER(TRIM(new_channel)) = 'PRIVATE BANKS' THEN 1 ELSE 0 END AS rules_matched,
       COUNT(*) AS issued_terms
FROM abhi_bi_platform_prod.ga.agent_v0
WHERE issued_in_pilot
GROUP BY 1, 2, 3
ORDER BY issued_terms DESC;
-- rules_matched = 2 -> e.g. Axis BB sits under Private Banks. C04 resolves: sub_channel rule wins.
