-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql


-- %sql
-- CHECK_ID: FWA-G-B00 | Confirm planned columns exist (names + types only)
-- sources : information_schema of both catalogs
-- reuses  : new
SELECT table_catalog, table_schema, table_name, column_name, data_type
FROM abhi_data_platform_prod.information_schema.columns
WHERE ((table_schema = 'gold'   AND table_name IN ('claims_data_mart', 'net_off_cancellation'))
    OR (table_schema = 'silver' AND table_name IN ('dim_customer', 'dim_customer_health')))
  AND lower(column_name) RLIKE '(city|state|pin|postal|manager|rm_|bm_|branch|gender|bmi|height|weight|ped|pre_existing|chronic|smok|customer_code|policy_id|policy_no|claim_id|claim_no|meta_|stp)'
UNION ALL
SELECT table_catalog, table_schema, table_name, column_name, data_type
FROM abhi_bi_platform_prod.information_schema.columns
WHERE table_schema = 'policy_mart' AND table_name = 'vw_noc_ssrs'
ORDER BY 1, 2, 3, 4;
-- Expect: claims_data_mart present (if 0 rows, the table name/catalog differs -> fix before B01)
--         NOC has zonal_manager / regional_manager / area_manager / branch_manager / current_rm_name
--         dim_customer_health has customer_code (else health stays at policy level)
