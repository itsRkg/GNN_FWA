-- Source: fwa_g hand-back 8 Dec 2026, section 11 (phase_B_fwa_checks_datapull_v2), copied as run.

%sql




-- %sql
-- CHECK_ID: FWA-G-C04 | Hierarchy column map (from SHEET_CONFIGS; rank 1 = top, FLS last)
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_hierarchy_column_map
USING DELTA AS
SELECT * FROM VALUES
 -- sheet,          level_rank, role,  config_label,                              code_column,             name_column
 ('AGENCY',        1, 'ZM',  'Zonal Manager',                              'zonal_manager_code',    'zonal_manager'),
 ('AGENCY',        2, 'RM',  'Regional Manager',                           'regional_manager_code', 'regional_manager'),
 ('AGENCY',        3, 'AM',  'Area Manager Name',                          'area_manager_code',     'area_manager'),
 ('AGENCY',        4, 'BM',  'BM Name',                                    'bm_code',               'branch_manager'),
 ('AGENCY',        5, 'FLS', 'Front line sales agent (FLS)/Agent',         'current_rm_code',       'current_rm_name'),
 ('AXIS_BB',       1, 'RM',  'Regional Manager',                           'regional_manager_code', 'regional_manager'),
 ('AXIS_BB',       2, 'AM',  'Area Manager Name',                          'area_manager_code',     'area_manager'),
 ('AXIS_BB',       3, 'FLS', 'FLS/Agent',                                  'current_rm_code',       'current_rm_name'),
 ('HDFC_BB',       1, 'RSM', 'RSM',                                        'regional_manager_code', 'regional_manager'),
 ('HDFC_BB',       2, 'ASM', 'ASM Name',                                   'area_manager_code',     'area_manager'),
 ('HDFC_BB',       3, 'FLS', 'FLS/ Agent',                                 'current_rm_code',       'current_rm_name'),
 ('PRIVATE_BANK',  1, 'RM',  'Regional Manager',                           'regional_manager_code', 'regional_manager'),
 ('PRIVATE_BANK',  2, 'AM',  'Area_ Manager_',                             'area_manager_code',     'area_manager'),
 ('PRIVATE_BANK',  3, 'FLS', 'Agent/FLS',                                  'current_rm_code',       'current_rm_name')
AS t(sheet, level_rank, role, config_label, code_column, name_column);
-- CHANNEL_ONLY (all other channels): no person levels; new_channel -> sub_channel are attributes.
-- Sheet rule used everywhere below (priority top-down):
--   sub_channel = 'Axis Bank BB' -> AXIS_BB | sub_channel = 'HDFC BB' -> HDFC_BB
--   new_channel IN ('Agency','Agency Partners') -> AGENCY | new_channel = 'Private Banks' -> PRIVATE_BANK
--   else CHANNEL_ONLY
