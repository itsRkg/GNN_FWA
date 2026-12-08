# fwa_g build SQL — index

Copied exactly from section 11 of `docs/handbacks/fwa_g_handback_20261208.md` (office AI run, 8 Dec 2026).
One file per notebook cell, in run order within each phase folder. Re-run order = folder order, then file number.

Notes:
- Phase B and Phase C notebooks reuse the ids C01–C04 for different cells; the folder tells them apart.
- `*_SUPERSEDED` files ran but were replaced by a later cell.
- `*_FAILED` files failed on Databricks and were replaced by later cells (hand-back §10). Do not re-run.
- Phase B has two `B04` cells: the first (vw_noc_ssrs city) was replaced by the second (`dim_customer_address`).
- Phase C `C07` (branch node) was replaced by `C21` (adds branch_name).
- `D02b` inserts 147 member nodes; D01 and D02 were not re-run after it.
- `phase_D0_adhoc_before_D` = two checks run in chat before Phase D (results in their comments).

| Folder | File | Cell id | Table written | Status |
|---|---|---|---|---|
| phase_B_fwa_checks_datapull_v2 | `01_header.sql` | header | — |  |
| phase_B_fwa_checks_datapull_v2 | `02_B00.sql` | FWA-G-B00 | — |  |
| phase_B_fwa_checks_datapull_v2 | `03_B01.sql` | FWA-G-B01 | — |  |
| phase_B_fwa_checks_datapull_v2 | `04_C01_claim_enrich_v0.sql` | FWA-G-C01 | fwa_g_claim_enrich_v0 |  |
| phase_B_fwa_checks_datapull_v2 | `05_B02.sql` | FWA-G-B02 | — |  |
| phase_B_fwa_checks_datapull_v2 | `06_B03.sql` | FWA-G-B03 | — |  |
| phase_B_fwa_checks_datapull_v2 | `07_B04_SUPERSEDED.sql` | FWA-G-B04 | — | superseded by the second B04 |
| phase_B_fwa_checks_datapull_v2 | `08_C01-CHK.sql` | FWA-G-C01-CHK | — |  |
| phase_B_fwa_checks_datapull_v2 | `09_B02b.sql` | FWA-G-B02b | — |  |
| phase_B_fwa_checks_datapull_v2 | `10_C02_policy_geo_v0_FAILED.sql` | FWA-G-C02 | fwa_g_policy_geo_v0 | FAILED (superseded) |
| phase_B_fwa_checks_datapull_v2 | `11_C02-CHK_FAILED.sql` | FWA-G-C02-CHK | — | FAILED (superseded) |
| phase_B_fwa_checks_datapull_v2 | `12_C03_member_profile_v0.sql` | FWA-G-C03 | fwa_g_member_profile_v0 |  |
| phase_B_fwa_checks_datapull_v2 | `13_C03-CHK.sql` | FWA-G-C03-CHK | — |  |
| phase_B_fwa_checks_datapull_v2 | `14_C03-grain-check.sql` | FWA-G-C03-grain-check | — |  |
| phase_B_fwa_checks_datapull_v2 | `15_B05.sql` | FWA-G-B05 | — |  |
| phase_B_fwa_checks_datapull_v2 | `16_C04_hierarchy_column_map.sql` | FWA-G-C04 | fwa_g_hierarchy_column_map |  |
| phase_B_fwa_checks_datapull_v2 | `17_B06.sql` | FWA-G-B06 | — |  |
| phase_B_fwa_checks_datapull_v2 | `18_B07.sql` | FWA-G-B07 | — |  |
| phase_B_fwa_checks_datapull_v2 | `19_header.sql` | header | — |  |
| phase_B_fwa_checks_datapull_v2 | `20_B04.sql` | FWA-G-B04 | — |  |
| phase_B_fwa_checks_datapull_v2 | `21_C02_member_city_v0.sql` | FWA-G-C02 | fwa_g_member_city_v0 |  |
| phase_B_fwa_checks_datapull_v2 | `22_C02-CHK.sql` | FWA-G-C02-CHK | — |  |
| phase_B_fwa_checks_datapull_v2 | `23_C02b_policy_city_v0.sql` | FWA-G-C02b | fwa_g_policy_city_v0 |  |
| phase_B_fwa_checks_datapull_v2 | `24_C02b-CHK.sql` | FWA-G-C02b-CHK | — |  |
| phase_C_fwa_datapull_v2 | `01_header.sql` | header | — |  |
| phase_C_fwa_datapull_v2 | `02_C01_label.sql` | FWA-G-C01 | fwa_g_label |  |
| phase_C_fwa_datapull_v2 | `03_C01-CHK.sql` | FWA-G-C01-CHK | — |  |
| phase_C_fwa_datapull_v2 | `04_C02_node_claim.sql` | FWA-G-C02 | fwa_g_node_claim |  |
| phase_C_fwa_datapull_v2 | `05_C02-CHK.sql` | FWA-G-C02-CHK | — |  |
| phase_C_fwa_datapull_v2 | `06_C03_node_policy_term.sql` | FWA-G-C03 | fwa_g_node_policy_term |  |
| phase_C_fwa_datapull_v2 | `07_C03-CHK.sql` | FWA-G-C03-CHK | — |  |
| phase_C_fwa_datapull_v2 | `08_C04_node_member.sql` | FWA-G-C04 | fwa_g_node_member |  |
| phase_C_fwa_datapull_v2 | `09_C05_node_hospital.sql` | FWA-G-C05 | fwa_g_node_hospital |  |
| phase_C_fwa_datapull_v2 | `10_C05-CHK.sql` | FWA-G-C05-CHK | — |  |
| phase_C_fwa_datapull_v2 | `11_C04-CHK.sql` | FWA-G-C04-CHK | — |  |
| phase_C_fwa_datapull_v2 | `12_C06_node_salesperson.sql` | FWA-G-C06 | fwa_g_node_salesperson |  |
| phase_C_fwa_datapull_v2 | `13_C07_node_branch_SUPERSEDED.sql` | FWA-G-C07 | fwa_g_node_branch | superseded by C21 |
| phase_C_fwa_datapull_v2 | `14_C08_edge_claim_member.sql` | FWA-G-C08 | fwa_g_edge_claim_member |  |
| phase_C_fwa_datapull_v2 | `15_C08-CHK.sql` | FWA-G-C08-CHK | — |  |
| phase_C_fwa_datapull_v2 | `16_C09_edge_claim_policy.sql` | FWA-G-C09 | fwa_g_edge_claim_policy |  |
| phase_C_fwa_datapull_v2 | `17_C09-CHK.sql` | FWA-G-C09-CHK | — |  |
| phase_C_fwa_datapull_v2 | `18_C10_edge_claim_hospital.sql` | FWA-G-C10 | fwa_g_edge_claim_hospital |  |
| phase_C_fwa_datapull_v2 | `19_C10-CHK.sql` | FWA-G-C10-CHK | — |  |
| phase_C_fwa_datapull_v2 | `20_C11_edge_member_policy.sql` | FWA-G-C11 | fwa_g_edge_member_policy |  |
| phase_C_fwa_datapull_v2 | `21_C11-CHK.sql` | FWA-G-C11-CHK | — |  |
| phase_C_fwa_datapull_v2 | `22_C06-CHK.sql` | FWA-G-C06-CHK | — |  |
| phase_C_fwa_datapull_v2 | `23_C12_edge_policy_seller.sql` | FWA-G-C12 | fwa_g_edge_policy_seller |  |
| phase_C_fwa_datapull_v2 | `24_C12-CHK.sql` | FWA-G-C12-CHK | — |  |
| phase_C_fwa_datapull_v2 | `25_C13_edge_claim_same_stay.sql` | FWA-G-C13 | fwa_g_edge_claim_same_stay |  |
| phase_C_fwa_datapull_v2 | `26_C13-CHK.sql` | FWA-G-C13-CHK | — |  |
| phase_C_fwa_datapull_v2 | `27_C14_seller_exposure.sql` | FWA-G-C14 | fwa_g_seller_exposure |  |
| phase_C_fwa_datapull_v2 | `28_C14-CHK.sql` | FWA-G-C14-CHK | — |  |
| phase_C_fwa_datapull_v2 | `29_C15_member_health_versions.sql` | FWA-G-C15 | fwa_g_member_health_versions |  |
| phase_C_fwa_datapull_v2 | `30_C15-CHK.sql` | FWA-G-C15-CHK | — |  |
| phase_C_fwa_datapull_v2 | `31_C16.sql` | FWA-G-C16 | — |  |
| phase_C_fwa_datapull_v2 | `32_header.sql` | header | — |  |
| phase_C_fwa_datapull_v2 | `33_C17_noc_names_v0.sql` | FWA-G-C17 | fwa_g_noc_names_v0 |  |
| phase_C_fwa_datapull_v2 | `34_C17-CHK.sql` | FWA-G-C17-CHK | — |  |
| phase_C_fwa_datapull_v2 | `35_C18_term_hierarchy_v0.sql` | FWA-G-C18 | fwa_g_term_hierarchy_v0 |  |
| phase_C_fwa_datapull_v2 | `36_C18-CHK.sql` | FWA-G-C18-CHK | — |  |
| phase_C_fwa_datapull_v2 | `37_C19_node_manager.sql` | FWA-G-C19 | fwa_g_node_manager |  |
| phase_C_fwa_datapull_v2 | `38_C19-CHK.sql` | FWA-G-C19-CHK | — |  |
| phase_C_fwa_datapull_v2 | `39_C20_edge_hierarchy.sql` | FWA-G-C20 | fwa_g_edge_hierarchy |  |
| phase_C_fwa_datapull_v2 | `40_C20-CHK.sql` | FWA-G-C20-CHK | — |  |
| phase_C_fwa_datapull_v2 | `41_C21_node_branch.sql` | FWA-G-C21 | fwa_g_node_branch |  |
| phase_C_fwa_datapull_v2 | `42_C21-CHK.sql` | FWA-G-C21-CHK | — |  |
| phase_C_fwa_datapull_v2 | `43_C22_edge_policy_branch.sql` | FWA-G-C22 | fwa_g_edge_policy_branch |  |
| phase_C_fwa_datapull_v2 | `44_C22-CHK.sql` | FWA-G-C22-CHK | — |  |
| phase_C_fwa_datapull_v2 | `45_C23_member_bmi_versions.sql` | FWA-G-C23 | fwa_g_member_bmi_versions |  |
| phase_C_fwa_datapull_v2 | `46_C24_member_bmi.sql` | FWA-G-C24 | fwa_g_member_bmi |  |
| phase_C_fwa_datapull_v2 | `47_C24-CHK.sql` | FWA-G-C24-CHK | — |  |
| phase_D_checks | `01_header.sql` | header | — |  |
| phase_D_checks | `02_D01.sql` | FWA-G-D01 | — |  |
| phase_D_checks | `03_D02.sql` | FWA-G-D02 | — |  |
| phase_D_checks | `04_D02b_node_member.sql` | FWA-G-D02b | fwa_g_node_member |  |
| phase_D_checks | `05_D03.sql` | FWA-G-D03 | — |  |
| phase_D_checks | `06_D04.sql` | FWA-G-D04 | — |  |
| phase_D_checks | `07_D05.sql` | FWA-G-D05 | — |  |
| phase_D_checks | `08_D05b.sql` | FWA-G-D05b | — |  |
| phase_D_checks | `09_D06.sql` | FWA-G-D06 | — |  |
| phase_D_checks | `10_D07a.sql` | FWA-G-D07a | — |  |
| phase_D_checks | `11_D07b.sql` | FWA-G-D07b | — |  |
| phase_D_checks | `12_D07c.sql` | FWA-G-D07c | — |  |
| phase_D_checks | `13_D07d.sql` | FWA-G-D07d | — |  |
| phase_D_checks | `14_D07e.sql` | FWA-G-D07e | — |  |
| phase_D_checks | `15_D08_schema_card.py` | FWA-G-D08 | fwa_g_schema_card |  |
| phase_D_checks | `16_D08-CHK.sql` | FWA-G-D08-CHK | — |  |
| phase_D_checks | `17_D08b.sql` | FWA-G-D08b | — |  |
| phase_D0_adhoc_before_D | `01_D00a.sql` | FWA-G-D00a | — |  |
| phase_D0_adhoc_before_D | `02_D00b.sql` | FWA-G-D00b | — |  |

## Which file builds each table

| Table | Built by (in run order; the last one is the current table) |
|---|---|
| fwa_g_claim_enrich_v0 | `phase_B_fwa_checks_datapull_v2/04_C01_claim_enrich_v0.sql` |
| fwa_g_edge_claim_hospital | `phase_C_fwa_datapull_v2/18_C10_edge_claim_hospital.sql` |
| fwa_g_edge_claim_member | `phase_C_fwa_datapull_v2/14_C08_edge_claim_member.sql` |
| fwa_g_edge_claim_policy | `phase_C_fwa_datapull_v2/16_C09_edge_claim_policy.sql` |
| fwa_g_edge_claim_same_stay | `phase_C_fwa_datapull_v2/25_C13_edge_claim_same_stay.sql` |
| fwa_g_edge_hierarchy | `phase_C_fwa_datapull_v2/39_C20_edge_hierarchy.sql` |
| fwa_g_edge_member_policy | `phase_C_fwa_datapull_v2/20_C11_edge_member_policy.sql` |
| fwa_g_edge_policy_branch | `phase_C_fwa_datapull_v2/43_C22_edge_policy_branch.sql` |
| fwa_g_edge_policy_seller | `phase_C_fwa_datapull_v2/23_C12_edge_policy_seller.sql` |
| fwa_g_hierarchy_column_map | `phase_B_fwa_checks_datapull_v2/16_C04_hierarchy_column_map.sql` |
| fwa_g_label | `phase_C_fwa_datapull_v2/02_C01_label.sql` |
| fwa_g_member_bmi | `phase_C_fwa_datapull_v2/46_C24_member_bmi.sql` |
| fwa_g_member_bmi_versions | `phase_C_fwa_datapull_v2/45_C23_member_bmi_versions.sql` |
| fwa_g_member_city_v0 | `phase_B_fwa_checks_datapull_v2/21_C02_member_city_v0.sql` |
| fwa_g_member_health_versions | `phase_C_fwa_datapull_v2/29_C15_member_health_versions.sql` |
| fwa_g_member_profile_v0 | `phase_B_fwa_checks_datapull_v2/12_C03_member_profile_v0.sql` |
| fwa_g_noc_names_v0 | `phase_C_fwa_datapull_v2/33_C17_noc_names_v0.sql` |
| fwa_g_node_branch | `phase_C_fwa_datapull_v2/13_C07_node_branch_SUPERSEDED.sql` → `phase_C_fwa_datapull_v2/41_C21_node_branch.sql` |
| fwa_g_node_claim | `phase_C_fwa_datapull_v2/04_C02_node_claim.sql` |
| fwa_g_node_hospital | `phase_C_fwa_datapull_v2/09_C05_node_hospital.sql` |
| fwa_g_node_manager | `phase_C_fwa_datapull_v2/37_C19_node_manager.sql` |
| fwa_g_node_member | `phase_C_fwa_datapull_v2/08_C04_node_member.sql` → `phase_D_checks/04_D02b_node_member.sql` |
| fwa_g_node_policy_term | `phase_C_fwa_datapull_v2/06_C03_node_policy_term.sql` |
| fwa_g_node_salesperson | `phase_C_fwa_datapull_v2/12_C06_node_salesperson.sql` |
| fwa_g_policy_city_v0 | `phase_B_fwa_checks_datapull_v2/23_C02b_policy_city_v0.sql` |
| fwa_g_schema_card | `phase_D_checks/15_D08_schema_card.py` |
| fwa_g_seller_exposure | `phase_C_fwa_datapull_v2/27_C14_seller_exposure.sql` |
| fwa_g_term_hierarchy_v0 | `phase_C_fwa_datapull_v2/35_C18_term_hierarchy_v0.sql` |
