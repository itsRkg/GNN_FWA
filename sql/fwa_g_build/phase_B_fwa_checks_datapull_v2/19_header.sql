-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql
-- =====================================================================
-- fwa_g_build : P-4 City - REPLACES FWA-G-B04 and FWA-G-C02 in fwa_g_enrich_v1.sql
-- Source now: silver.dim_customer_address (current address per customer_code)
-- vw_noc_ssrs and net_off_cancellation are no longer used for city.
-- Run order: G-B04 -> G-C02 -> G-C02-CHK -> G-C02b -> G-C02b-CHK
-- =====================================================================
