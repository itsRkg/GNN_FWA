-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_C_fwa_datapull_v2), copied as run.

%sql






-- %sql
-- FWA-G-C06-CHK
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       COUNT_IF(channel_values > 1) AS agents_in_multiple_channels
FROM abhi_bi_platform_prod.ga.fwa_g_node_salesperson;
