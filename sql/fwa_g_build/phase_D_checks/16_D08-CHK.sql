-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_D_checks), copied as run.

%sql




-- %sql
-- FWA-G-D08-CHK | schema card: one row per (table, column); columns still tagged ASK
SELECT COUNT(*) AS rows, COUNT(DISTINCT table_name, column_name) AS keys,
       COUNT(DISTINCT table_name) AS tables,
       COUNT_IF(available_at = 'ASK') AS columns_tagged_ask
FROM abhi_bi_platform_prod.ga.fwa_g_schema_card;
