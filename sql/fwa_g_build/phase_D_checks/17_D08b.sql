-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql




-- %sql
-- FWA-G-D08b | list the ASK-tagged columns (to tag by hand or put on the ASK list)
SELECT table_name, column_name, data_type, fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_schema_card
WHERE available_at = 'ASK'
ORDER BY table_name, column_name;
