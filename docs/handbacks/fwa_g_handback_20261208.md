# fwa_g hand-back — 8 Dec 2026


**Project:** GNN_FWA · **Playbook:** 12_data_pull_playbook_v2.md (v2.5) · **Prepared by:** Risheek Ghosh
**Content rule (playbook rule 6):** counts, percentages, column names, types and non-personal code values only. No row-level customer data. Seller codes are shown; seller and manager names are not. Hospital names are shown because they are not personal data.


---


## 1. Run summary


| Item | Value |
|---|---|
| Run date | 8 Dec 2026 (cells ran 06:05–09:45 UTC) |
| Cluster | Not recorded in the exported notebooks (ASK) |
| Notebooks | `fwa_checks_datapull_v2` (Phase B), `fwa_datapull_v2` (Phase C), `phase_D_checks` (Phase D). **Deviation:** the playbook asks for one notebook `fwa_g_build`; the work was split across three. All cells use FWA-G-* ids. |
| Window | Claims intimated **2022-01-01 .. 2026-08-31** (END_DATE = 2026-08-31, latest complete month; T3 shows min/max intimation 2022-01-01 / 2026-08-31). Policies issued from 2022-01-01. Matches the Phase 3 window (`ga.fwa_pull_params_v0`). |
| Write location | `abhi_bi_platform_prod.ga.fwa_g_*` only. No Phase 3 table changed. |


**Phase status**


| Phase | Status | Note |
|---|---|---|
| A | DONE | Reused the Phase 3 notebooks (`fwa_datapull`, `phase_3_datachecks`); no new fwa_g cells needed. |
| B | DONE| Hierarchy map shown and approved (go-ahead received 8 Dec). C-1, C-3 and the smoking/height/weight flags data fill rate very low; see §3. |
| C | DONE | 27 fwa_g tables, all MUST tables present. Manager hierarchy built after the OK. |
| D | DONE | T2 failed on 174 claim→member edges; fix D02b inserted 147 member nodes. **D01 and D02 were not re-run after the fix. User said to ignore such claims** |
| E | This file | — |


**Skipped / not built, and why**
- **`fwa_g_dictionary`** was not built. `ga.fwa_g_schema_card` covers table × column × tag × fill; meanings are in §7.
- **`fwa_g_edge_salesperson_branch`** was not built. `fwa_g_edge_policy_branch` (PolicyTerm → Branch) was built instead.
- **`fwa_g_edge_reports_to`** was built under the name **`fwa_g_edge_hierarchy`** (`edge_type = 'REPORTS_TO'` plus `POLICY_<role>` edges). It does not yet have the `source_type` and `skipped_roles` columns.
- **The salesperson node was not rebuilt with managers.** Managers and FLS are a separate node table, `fwa_g_node_manager`.
- **C-1 balance SI, C-3 stage timestamps, C-4 outcome detail, C-6, C-7, P-2:** not pulled (LATER or out of time).
- **Approved amount and bill-head amounts:** excluded from node tables by decision (leak risk; see §3).


---


## 2. Reuse sheet (Phase A) + quick checks


| Side | Item | Notebook + cell | What it gives | Reuse? | Note |
|---|---|---|---|---|---|
| Claim | Scoped claims, one row per claim | fwa_datapull FWA-PULL-01A / 01B | `ga.claim_v0` from `policy_mart.vw_claimtab`; cashless + retail + non-group filters | yes | Spine for `fwa_g_node_claim` |
| Claim | Term resolution | fwa_datapull FWA-PULL-01A | `matched_policy_id`, `matched_term_start/end`, `term_match_status` | yes | 204 claims have no resolved term |
| Claim | Patient age | phase_3_datachecks FWA-P3-01 | `ga.fwa_phase3_scope_dq_v1` age columns (labelled scope only) | yes | `patient_dob` not carried |
| Policy | Policy term from NOC | fwa_datapull FWA-PULL-02 | `ga.policy_v0` (ACTIVE row, earliest transaction per term) | yes | P-1 checked in B03 |
| Policy | Issued-in-window flag | fwa_datapull FWA-PULL-04 | `issued_in_pilot`, `referenced_by_pilot_claim` | yes | Exposure base |
| Member | Insured-pair roster | fwa_datapull FWA-PULL-03 | `ga.member_v0` (policy_id + member_code, DOB, proposer/payer) | yes | DOB rule → `member_dob_status` |
| Label | Source precedence | fwa_datapull FWA-PULL-05 | `ga.fwa_label_audit_v0` | yes | |
| Label | Scope | fwa_datapull FWA-SCOPE-01 / 02 | `ga.fwa_scope_claim_v1` (64,374 claims) | yes | |
| Hospital | Key | — | Phase 3 ROHINI-first `hospital_key` | **no** | Key = `hospital_code` (Risheek's decision) |


**Quick checks**


| Side | Check | Result |
|---|---|---|
| Claim | Scoped claims from 2022, one row per claim | 432,140 rows = 432,140 distinct ✔ |
| Policy | Claim finds its term; issuance row | 431,936 / 432,140 (99.95%) matched. Kept row is the issuance row for 100% of claim-linked terms (transaction_type = Policy) |
| Member | Claim finds its member | 432,137 / 432,140 have a member_code. 147 of those members are not on any resolved term roster (fixed in D02b) |
| Label | 64,374 reproduced | 64,374 claims, 27,864 positive (y=1), 36,510 negative ✔ |


---


## 3. Gap sheet (Phase B)


### 3.1 Claim side


| Id | Status | Source | Result | Tag |
|---|---|---|---|---|
| C-1 Balance SI | NOT DONE | — | Not pulled | Risheek said to ignore this for now |
| C-2 Amounts by stage | FOUND | `gold.claims_data_mart` (join on `claim_id` = `claim_v0.source_claim_id`: 432,140 / 432,140, no duplicates, claim_no agrees 100%) | See table below | see below |
| C-3 Stage timestamps | PARTIAL | claims data mart | `expected_date_of_admission`, `date_of_discharge` pulled. **Pre-auth received/approved date and final-bill received date not found** | key (time) / ASK |
| C-4 Outcome | Pulled to working table only | claims data mart | Kept in `fwa_g_claim_enrich_v0` (audit); not on nodes | outcome |
| C-5 ICD | Carried from claim_v0 | — | Format/fill-by-label check not re-run in fwa_g | intimation (assumed) |
| C-6 Hospital code ↔ ROHINI | Partly | `fwa_g_node_hospital` | 30 of 14,255 hospital codes have more than one ROHINI | key |


**C-2 amounts — labelled scope (y=0: 36,510 · y=1: 27,864)**


| Column | Fill y=0 / y=1 | Zero or negative (share of filled) y=0 / y=1 | Decision |
|---|---|---|---|
| `estimate_amount_raw` (Claimtab) | 100.0 / 99.99 | 0.04 / 6.46 | Same value as claim amount in 64,370 / 64,374 claims → duplicate |
| `claim_amount_raw` (Claimtab) | 100.0 / 99.99 | 0.04 / 6.46 | Same value as `total_claimed_amount` in 64,370 / 64,374 |
| `total_claimed_amount` (data mart) | 100.0 / 99.99 | 0.04 / 6.46 | **Kept** on claim node (final_bill). Flag `claimed_amount_nonpositive` added; 9,779 of 432,140 claims. Handling decided later |
| `total_approved_amount` | 100.0 / 100.0 | 0.53 / **97.18** | **Excluded** (outcome; effectively the label) |
| `room_charges_billed_amt` | 99.92 / 85.73 | 26.58 / 65.14 | **Excluded** (appears filled after adjudication) |
| `invst_chrg_billed_amt` | 99.92 / 85.73 | 21.87 / 65.91 | Excluded |
| `prof_fee_charg_billed_amt` | 99.92 / 85.73 | 20.96 / 65.74 | Excluded |
| `misc_chrg_billed_amt` | 99.92 / 85.73 | 42.29 / 39.79 | Excluded |


### 3.2 Policy and sourcing side


| Id | Status | Result | Tag |
|---|---|---|---|
| P-1 Issuance row | FOUND | Every kept `policy_v0` row has transaction_type Policy (case varies: Policy / policy / POLICY). 0 non-issuance rows among 303,543 claim-linked terms | issuance |
| P-3 STP/NSTP | FOUND | Values STP / NSTP (plus 1,330 lower-case `stp`). Blank on 186 issued terms, 10 claim-linked. Stored as `UPPER(TRIM())` on the node | issuance |
| P-4 City | FOUND (customer city); sourcing city NOT FOUND | `vw_noc_ssrs.city` equals the customer's NOC permanent city for 303,478 / 303,478 filled policies, so it is customer city, not sourcing city. City now taken from `silver.dim_customer_address` (current, `meta_effective_edate IS NULL`): member level 99.17% filled, 5,516 conflicts left blank; policy level 99.01% filled, 1,268 policies with members in different cities | issuance (current address — not as at issuance) |
| P-5 Channel | FOUND | 52 new_channel × sub_channel combinations over 4,165,195 issued terms (top: Policy Bazaar 1,051,352; Tied Agency 850,630; Agency Partners 537,634; HDFC BB 329,727; Axis Bank BB 306,350) | filter |
| P-6 Hierarchy | FOUND | §4 | issuance (but current mapping, see §4) |
| P-7 Dummy sellers | PARTIAL | Top seller codes in §6 T5. Codes 5100357 (Policy Bazaar) and 5100003 (Direct Telesales) behave as channel/house codes. Names not listed (rule 6) | key / ASK |


### 3.3 Member side


| Id | Status | Result | Tag |
|---|---|---|---|
| M-1 Gender | FOUND | `silver.dim_customer.gender`: 99.97% of member nodes, 0 conflicts | issuance |
| M-1 Other dim_customer fields | FOUND | occupation 88.11%, marital status 39.15%, annual income 0% filled (working table `fwa_g_member_profile_v0`) | issuance |
| M-1 PED / chronic | FOUND in `dim_customer_health` | PED filled on 19.56% of y=1 vs 10.36% of y=0 labelled claims | M-2 |
| M-1 BMI | FOUND in `dim_customer_health.bmi` (member level: policy_id + customer_code) | 99.98% filled both labels; median 23.2 (y=0) / 23.6 (y=1); outside 10–70 on 1,855 (y=0) / 1,064 (y=1); out-of-range by age: 355 / 6,254 under 18, 2,569 / 58,107 aged 18+ | issuance (use `bmi_first`) |
| M-1 Height, weight, smoking | NOT FOUND | Column names not confirmed | ASK |
| M-2 Flag versions | FOUND | `fwa_g_member_health_versions`: 6,501,123 version rows, 814,179 member-terms | see below |


**M-2 timing (labelled claims)**


| | y=0 | y=1 |
|---|---|---|
| Health/BMI first written before term start | 2,299 | 2,557–2,558 |
| First written on/after intimation | 27,804 | 16,547–16,548 |
| PED value changed across versions | 375 | 748 |
| PED blank in first version, filled later | 560 | 857 |
| BMI value changed across versions | 27 | 37 |


**Read:** BMI and PED share the same `meta_load_ts` pattern, and BMI almost never changes. So `meta_load_ts` looks like a platform load date, not a capture date. Most PED values are stable; post-claim updates are about twice as common for y=1 but explain only about 2 of the ~9-point fill gap. **Decision:** use first-version values (`bmi_first`, first-version PED) and keep a `ped_changed` flag.


---


## 4. Hierarchy column map + checks


Built as `ga.fwa_g_hierarchy_column_map` from SHEET_CONFIGS. **Approved; manager build done.**


**Sheet rule (priority top-down):** sub_channel = 'Axis Bank BB' → AXIS_BB · sub_channel = 'HDFC BB' → HDFC_BB · new_channel in ('Agency', 'Agency Partners') → AGENCY · new_channel = 'Private Banks' → PRIVATE_BANK · else CHANNEL_ONLY. Overlap check (B05): every issued term matches at most one rule.


| Sheet | Rank | Role | code_column | name_column | Fill % (issued terms from 2022) | Distinct codes |
|---|---|---|---|---|---|---|
| AGENCY (1,388,264 terms) | 1 | ZM | zonal_manager_code | zonal_manager | 93.75 | 15 |
| | 2 | RM | regional_manager_code | regional_manager | **12.18** | 15 |
| | 3 | AM | area_manager_code | area_manager | 80.14 | 64 |
| | 4 | BM | bm_code | branch_manager | 86.02 | 406 |
| | 5 | FLS | current_rm_code | current_rm_name | 83.63 | 2,196 |
| AXIS_BB (306,350) | 1 | RM | regional_manager_code | regional_manager | 95.00 | 17 |
| | 2 | AM | area_manager_code | area_manager | 41.41 | 17 |
| | 3 | FLS | current_rm_code | current_rm_name | 95.38 | 334 |
| HDFC_BB (329,727) | 1 | RSM | regional_manager_code | regional_manager | **7.01** | 18 |
| | 2 | ASM | area_manager_code | area_manager | **3.73** | 23 |
| | 3 | FLS | current_rm_code | current_rm_name | **6.62** | 293 |
| PRIVATE_BANK (293,216) | 1 | RM | regional_manager_code | regional_manager | 54.75 | 24 |
| | 2 | AM | area_manager_code | area_manager | 54.07 | 34 |
| | 3 | FLS | current_rm_code | current_rm_name | 77.05 | 387 |
| CHANNEL_ONLY (1,847,638) | — | — | — | — | No person levels (incl. Policy Bazaar 1,051,352) | — |


**At issuance or current? (B07)** Child codes with more than one parent across 2022–26: AGENCY BM→AM 1 / 356, FLS→next 1 / 2,049; 0 in every other link and sheet. **Read: current mapping applied to old policies, not stamped at issuance.** Built edges (C20) show the same: 6 of 3,031 children report to two parents.


**Built (C17–C20)**
- NOC names joined on `policy_id` (issuance rows): 303,533 policy_ids, all found. 32,258 have more than one NOC issuance row, but 0 branch-name or RM-name conflicts.
- `fwa_g_node_manager`: 3,185 nodes — ZM 11, RM 35, AM 98, BM 371, FLS 2,632, RSM 15, ASM 23. Name fill ~100% (ZM 90.91%). Codes with more than one name: FLS 10, BM 1, RM 1, RSM 1.
- `fwa_g_edge_hierarchy`: 158,917 PolicyTerm → lowest filled level (FLS 134,841; BM 9,333; RM 8,581; AM 5,095; ZM 775; RSM 222; ASM 70) + 3,037 REPORTS_TO (next filled level up; blank levels skipped).


---


## 5. Tables created


| Table | Grain / PK | Rows | Main date range / note |
|---|---|---|---|
| fwa_g_label | claim_no | 64,374 | y=1 27,864 |
| fwa_g_node_claim | id = Claim:<claim_no> | 432,140 | intimation 2022-01-01 .. 2026-08-31 |
| fwa_g_node_policy_term | id = PolicyTerm:<policy_id>\|<term_start>\|<term_end> | 303,543 | terms with ≥1 scoped claim, any issue year |
| fwa_g_node_member | id = Member:<member_code> | 665,058 + 147 (D02b) = **665,205 expected** | D01 count taken before the fix |
| fwa_g_node_hospital | id = Hospital:<hospital_code> | 14,255 | |
| fwa_g_node_salesperson | id = SalesPerson:<agent_code> | 124,511 | agents only; `name` 0% filled |
| fwa_g_node_manager | id = SalesPerson:<role>:<code> | 3,185 | managers + FLS |
| fwa_g_node_branch | id = Branch:<branch_code> | 288 | branch_name 93.75% |
| fwa_g_edge_claim_member | src claim → dst member | 432,137 | |
| fwa_g_edge_claim_policy | claim → policy term | 431,936 | |
| fwa_g_edge_claim_hospital | claim → hospital | 432,107 | |
| fwa_g_edge_member_policy | member → policy term | 814,300 | = distinct pairs |
| fwa_g_edge_policy_seller | policy term → agent | 303,541 | |
| fwa_g_edge_hierarchy | policy → lowest level; child → parent | 161,954 | 158,917 + 3,037 |
| fwa_g_edge_policy_branch | policy term → branch | 303,032 | 511 terms without branch code |
| fwa_g_edge_claim_same_stay | later claim → previous claim (same member + hospital_code + doa) | 11,412 | chain, no self-loops |
| fwa_g_seller_exposure | seller × issue month × business_type × channel × branch | 1,125,606 rows; 4,165,186 terms | all issuance rows from 2022 with an agent |
| fwa_g_member_health_versions | member × policy_id × version | 6,501,123 | 814,179 member-terms |
| fwa_g_member_bmi_versions | member × policy_id × version (bmi not null) | — | |
| fwa_g_member_bmi | member_code + policy_id | 813,998 | `bmi_first`, `bmi_current` |
| fwa_g_member_city_v0 | policy_id + member_code | 814,282 | |
| fwa_g_policy_city_v0 | policy_id | 303,533 | |
| Working tables | — | — | fwa_g_claim_enrich_v0 (432,140; includes excluded outcome columns), fwa_g_member_profile_v0 (814,282), fwa_g_noc_names_v0 (303,533), fwa_g_term_hierarchy_v0, fwa_g_hierarchy_column_map (14) |
| fwa_g_schema_card | table × column | 307 | 27 tables profiled |


---


## 6. Check report (Phase D)


| # | Check | Result | Status |
|---|---|---|---|
| T1 | COUNT(*) = COUNT(DISTINCT id), every node table | All 7 node tables and the keyed side tables equal | **PASS** (re-run after D02b pending) |
| T2 | Edge endpoints exist | 0 orphans on 8 of 9 edge types. claim → member: **174 dst orphans** (members of claims whose term did not resolve). D02b inserted **147** member nodes (`member_dob_status = 'NOT_ON_ROSTER'`) | **FAIL → fixed, re-run D02 to confirm** |
| T3 | Claim nodes = scoped claims; labelled = 64,374 | 432,140 = 432,140; 64,374 labelled; intimation 2022-01-01 .. 2026-08-31 | **PASS** |
| T4 | Exactly 1 member / policy term / hospital per claim | 0 edges: member 3, policy term 204, hospital 33. More than 1: 0 everywhere. None of the 0-edge claims is labelled | **WARN** |
| T5 | Degree distribution | below | report |
| T10 | Label integrity | 64,374 rows, y only 0/1, 0 claims missing from nodes | **PASS** |
| T11 | Seller exposure = issuance rows from 2022 | 4,165,186 vs 4,165,195; gap = 9 terms without agent_code (excluded by design); 0 sellers missing from nodes | **WARN** |
| §6.2 | Join path claim → policy → agent → lowest level → parent | 432,735 rows for 432,140 claims (595 fan-out rows from the 6 children with two parents); 432,528 reach an agent; 227,037 reach a hierarchy level; 207,004 reach a parent | report |


**T5 — degree (p50 / p90 / p99 / max)**


| Metric | Nodes | p50 | p90 | p99 | max |
|---|---|---|---|---|---|
| Claims per hospital | 14,255 | 7 | 60 | 398 | 9,211 |
| Claims per member | 289,178 | 1 | 2 | 6 | **557** |
| Claims per policy term | 303,543 | 1 | 2 | 5 | **178** |
| Claim-linked policies per agent | 40,176 | 2 | 9 | 52 | 59,718 |
| Claim-linked policies per FLS | 2,632 | 20 | 123 | 470 | 2,227 |
| Issued terms per agent (exposure) | 124,186 | 4 | 39 | 250 | **978,930** |


**T5 — top 20 hospitals by scoped claims**


| hospital_code | Hospital | City, state | Claims | Share % |
|---|---|---|---|---|
| OP2290157118 | Visit Health Private Limited | delhi, delhi | 9,211 | 2.13 |
| OP2286680358 | Phasorz Technologies Private Limited | chennai, tamil nadu | 3,626 | 0.84 |
| HS00001252 | Medanta The Medicity | gurugram, haryana | 2,356 | 0.55 |
| HS00001748 | Sarvodaya Hospital & Research Centre | ballabgarh, haryana | 2,182 | 0.50 |
| HS00001279 | Sir Ganga Ram Hospital | delhi, delhi | 2,114 | 0.49 |
| HS00000770 | Metro Heart Institute With Multispeciality | faridabad, haryana | 2,008 | 0.46 |
| HS2396214018 | PLUNES TECHNOLOGIES PRIVATE LIMITED | gurugram, haryana | 1,930 | 0.45 |
| OP2285987280 | SVAAS WELLNESS LIMITED | hyderabad, telangana | 1,727 | 0.40 |
| HS00000939 | Indraprastha Apollo Hospitals | delhi, delhi | 1,638 | 0.38 |
| HS00000375 | Fortis Escorts Hospital | faridabad, haryana | 1,624 | 0.38 |
| HS00001206 | Max Super Speciality Hospital Vaishali | ghaziabad, uttar pradesh | 1,595 | 0.37 |
| HS00004540 | Dr. B L Kapur Memorial Hospital | delhi, delhi | 1,559 | 0.36 |
| HS00001769 | Qrg Health City | faridabad, haryana | 1,529 | 0.35 |
| HS00001234 | Max Super Speciality Hospital - Shalimar Bagh | delhi, delhi | 1,520 | 0.35 |
| HS00001248 | Dayanand Medical College & Hospital (Hero DMC Heart Institute) | ludhiana, punjab | 1,473 | 0.34 |
| HS00001205 | Max Super Specialty Hospital (Balaji Medical) | delhi, delhi | 1,419 | 0.33 |
| HS00001397 | Asian Institute Of Medical Sciences | faridabad, haryana | 1,391 | 0.32 |
| HS00001236 | Max Super Specialty Hospital (Devki Devi Foundation) | delhi, delhi | 1,276 | 0.30 |
| HS00056029 | MEDANTA HOLDING PRIVATE LIMITED | lucknow, uttar pradesh | 1,226 | 0.28 |
| HS00001387 | Fortis Memorial Research Institute | gurugram, haryana | 1,193 | 0.28 |


**T5 — top 20 agent codes by claim-linked policy terms** (names omitted, rule 6)


| agent_code | new_channel | sub_channel | Claim-linked terms | Share % |
|---|---|---|---|---|
| 5100357 | Policy Bazaar | Policy Bazaar | 59,718 | 19.67 |
| 2101492 | HDFC Bank | HDFC BB | 17,032 | 5.61 |
| 2100465 | HDFC Bank | HDFC BB | 7,406 | 2.44 |
| 5100003 | Direct | Direct Telesales | 4,552 | 1.50 |
| I0002702 | Policy Bazaar | Policy Bazaar | 2,801 | 0.92 |
| 5100376 | Policy Bazaar | Policy Bazaar | 2,093 | 0.69 |
| 2110705 | AXIS Bank | Axis Bank Tele | 1,957 | 0.64 |
| 5100405 | Broking | POSP | 1,753 | 0.58 |
| 2100825 | Private Banks | AU Bank | 1,268 | 0.42 |
| 2121037 | AXIS Bank | Axis Bank Tele | 1,108 | 0.37 |
| 2113436 | HDFC Bank | HDFC BB | 1,054 | 0.35 |
| ABH1180151 | Agency | Tied Agency | 1,007 | 0.33 |
| 2103129 | Broking | CAB | 918 | 0.30 |
| 5100403 | DIGITAL ALLIANCES | Online Partners | 876 | 0.29 |
| 2100633 | HDFC Bank | HDFC Tele | 808 | 0.27 |
| 2101239 | HDFC Bank | HDFC BB | 653 | 0.22 |
| ABH1188083 | Agency | Tied Agency | 482 | 0.16 |
| 5100128 | DIGITAL ALLIANCES | Online Partners | 475 | 0.16 |
| 5100240 | Broking | POSP | 466 | 0.15 |
| I0046536 | Direct | Tele Agency | 460 | 0.15 |


**Key findings from Phase D**
1. **Label gap of 12 months.** No labels for claims intimated **Mar 2024 – Feb 2025**; Mar 2025 has only 165. Labels come from different sources in different periods: FRAUD_LIST (2022 only, all positive), GDNA (2022 – Feb 2024), PMS_V4 (Mar 2025 onwards).
2. **Positive share changes with source and time.** 26–38% in most 2022–23 months, about 50–60% from Oct 2023 to Feb 2024, and 21–69% in 2025–26. Jan–Feb 2022 are 100% positive (fraud-list labels only). A time-based split will cross a label-source change.
3. **Non-hospital codes are hospital hubs.** The largest "hospital" (OP2290157118, Visit Health, 2.13% of claims) and three others in the top 8 (Phasorz Technologies, Plunes Technologies, SVAAS Wellness) look like aggregators or technology platforms, not hospitals.
4. **One seller code is a super-hub.** Agent 5100357 (Policy Bazaar) holds 19.67% of claim-linked terms; one agent code carries 978,930 issued terms (~23.5% of exposure). Direct Telesales 5100003 is also a house code. Both distort seller-level features.
5. **Extreme member and policy degrees.** Up to 557 claims on one member and 178 on one policy term (p99 is 6 and 5).
6. **Agent names are not on the salesperson node** (`name` 0% filled), although `agent_name` is 99.99% filled in `fwa_g_noc_names_v0`.


---


## 7. Data card


### 7.1 Schema card — `ga.fwa_g_schema_card`


Built by FWA-G-D08: **27 tables, 307 columns** (one row per table × column). **81 columns are tagged ASK.** The full 307-row card is in the table; this export does not include its rows. To add it here, run:
`SELECT * FROM abhi_bi_platform_prod.ga.fwa_g_schema_card ORDER BY table_name, column_name`.


**ASK-tagged columns and proposed tags**


| Table | Columns (fill %) | Proposed tag |
|---|---|---|
| fwa_g_claim_enrich_v0 (working) | actual_claim_status, dm_claim_status, approved_date (68.77), claim_repudiation_date (30.22), repudiation_category (29.83), finalclosuredate_date (86.38), lastaction_date (99.95), total_approved_amount (99.9) | outcome — excluded |
| fwa_g_claim_enrich_v0 (working) | pkg / misc / invst / ot / icu / room / ambulance / prof_fee / med_cons billed amounts (93.56 each), hospital_discount_amount (99.97) | final_bill but leak risk — excluded |
| fwa_g_claim_enrich_v0 (working) | bank_branch (85.35), bank_branch_code (0.0), policy_inception_date (64.51), policy_pincode (92.77) | issuance (not used on nodes) |
| fwa_g_claim_enrich_v0 (working) | dm_claim_no_agrees, dm_meta_load_ts | audit |
| fwa_g_node_claim | policy_pincode_raw (92.77) | issuance |
| fwa_g_node_hospital | hospital_name (100), rohini (98.73), city (99.98), state (99.98), pincode (98.75) | key (static hospital attribute) |
| fwa_g_node_policy_term | transaction_type (100) | audit |
| fwa_g_node_salesperson | role, is_agent, key_type (100), name (0.0) | key |
| fwa_g_node_manager | role, level_rank, sheets, n_claim_linked_terms (100), name (99.97) | key / audit |
| fwa_g_node_branch | branch_name (93.75) | key |
| fwa_g_edge_hierarchy | sheet, n_terms, last_date (100) | audit |
| fwa_g_edge_policy_seller | seller_role (100) | key |
| fwa_g_seller_exposure | issue_month, n_policy_terms_issued (100), n_members_insured (98.29) | issuance (counts) |
| fwa_g_member_bmi_versions | bmi (100) | issuance (first version only) |
| fwa_g_member_profile_v0 (working) | pre_existing_disease (8.59), chronic_disease_type (22.56), occupation_description (88.11), marital_status_description (39.15), annual_income (0.0), health_versions, health_first_version_ts, customer_current_rows | M-2 / issuance / audit |
| fwa_g_noc_names_v0 (working) | agent_name (99.99), branch_name (99.83), zonal_manager (51.89), regional_manager (23.39), area_manager (59.75), branch_manager (47.22), current_rm_name (49.96), noc_rows, *_values | key / audit |
| fwa_g_term_hierarchy_v0, fwa_g_hierarchy_column_map | structure columns | key |
| fwa_g_member_city_v0, fwa_g_policy_city_v0 | address_found, members, members_with_city | audit |


**Notes for the card**
- 9,779 claims have `total_claimed_amount` ≤ 0 (flag `claimed_amount_nonpositive`).
- 56,666 member nodes (8.5%) have `member_dob_status = 'CONFLICT'`; 0 MISSING; 147 added as 'NOT_ON_ROSTER'.
- `stp_nstp` and `transaction_type` have mixed case in the source; normalised with `UPPER(TRIM())` on the node.
- BMI outside 10–70: about 4.5% of labelled claims. Clean (set to blank or cap) at feature time.
- City is the **current** address, not the address at issuance.


### 7.2 Table cards — join keys


| From | Join | To |
|---|---|---|
| fwa_g_edge_claim_member.src / .dst | = | fwa_g_node_claim.id / fwa_g_node_member.id |
| fwa_g_edge_claim_policy.src / .dst | = | fwa_g_node_claim.id / fwa_g_node_policy_term.id |
| fwa_g_edge_claim_hospital.src / .dst | = | fwa_g_node_claim.id / fwa_g_node_hospital.id |
| fwa_g_edge_member_policy.src / .dst | = | fwa_g_node_member.id / fwa_g_node_policy_term.id |
| fwa_g_edge_policy_seller.src / .dst | = | fwa_g_node_policy_term.id / fwa_g_node_salesperson.id |
| fwa_g_edge_hierarchy (POLICY_*) .src / .dst | = | fwa_g_node_policy_term.id / fwa_g_node_manager.id |
| fwa_g_edge_hierarchy (REPORTS_TO) .src / .dst | = | fwa_g_node_manager.id / fwa_g_node_manager.id |
| fwa_g_edge_policy_branch.src / .dst | = | fwa_g_node_policy_term.id / fwa_g_node_branch.id |
| fwa_g_edge_claim_same_stay.src / .dst | = | fwa_g_node_claim.id (later) / fwa_g_node_claim.id (earlier) |
| fwa_g_label.claim_no | = | fwa_g_node_claim.claim_no |
| fwa_g_member_bmi, fwa_g_member_health_versions (member_code, policy_id) | = | fwa_g_node_claim (member_code, matched_policy_id) |
| fwa_g_seller_exposure.seller_code | = | fwa_g_node_salesperson.code |


**Example join (run, FWA-G-D07e):** claim → policy term → agent → lowest hierarchy level → parent. 432,735 rows for 432,140 claims; 432,528 reach an agent; 207,004 reach a parent.


**Note:** the agent node (key `agent_code`) and the FLS node (key `current_rm_code`, in `fwa_g_node_manager`) are not linked. In Banca, the FLS may be the real seller (ASK).


### 7.3 Label and split facts


- 64,374 labelled claims, 27,864 positive (43.3%).
- `dod` present on 100% of labelled claims in every month with labels.
- Latest month with a reasonable number of labels: **2026-08** (3,096 labelled).
- **No labels** for Mar 2024 – Feb 2025.


**By selected_label_source × intimation year**


| Source | Year | Labelled | Positives | Positive % |
|---|---|---|---|---|
| FRAUD_LIST | 2022 | 912 | 912 | 100.00 |
| GDNA | 2022 | 10,818 | 3,705 | 34.25 |
| GDNA | 2023 | 14,816 | 4,728 | 31.91 |
| GDNA | 2024 | 1,346 | 805 | 59.81 |
| PMS_V4 | 2025 | 16,475 | 6,460 | 39.21 |
| PMS_V4 | 2026 | 20,007 | 11,254 | 56.25 |


**By intimation month**


| Month | Claims | Labelled | Positives | Positive % | Labelled with dod % |
|---|---|---|---|---|---|
| 2022-01 | 3,276 | 290 | 290 | 100.00 | 100.00 |
| 2022-02 | 2,875 | 302 | 302 | 100.00 | 100.00 |
| 2022-03 | 3,711 | 450 | 369 | 82.00 | 100.00 |
| 2022-04 | 3,832 | 1,024 | 452 | 44.14 | 100.00 |
| 2022-05 | 4,145 | 989 | 346 | 34.98 | 100.00 |
| 2022-06 | 4,469 | 1,185 | 355 | 29.96 | 100.00 |
| 2022-07 | 4,738 | 1,161 | 302 | 26.01 | 100.00 |
| 2022-08 | 5,582 | 1,204 | 366 | 30.40 | 100.00 |
| 2022-09 | 5,276 | 1,334 | 436 | 32.68 | 100.00 |
| 2022-10 | 4,866 | 1,150 | 416 | 36.17 | 100.00 |
| 2022-11 | 4,973 | 1,320 | 502 | 38.03 | 100.00 |
| 2022-12 | 4,787 | 1,321 | 481 | 36.41 | 100.00 |
| 2023-01 | 4,508 | 1,428 | 408 | 28.57 | 100.00 |
| 2023-02 | 5,081 | 1,402 | 422 | 30.10 | 100.00 |
| 2023-03 | 5,875 | 1,457 | 371 | 25.46 | 100.00 |
| 2023-04 | 6,048 | 1,491 | 398 | 26.69 | 100.00 |
| 2023-05 | 5,285 | 1,467 | 383 | 26.11 | 100.00 |
| 2023-06 | 5,090 | 1,363 | 366 | 26.85 | 100.00 |
| 2023-07 | 5,731 | 1,505 | 392 | 26.05 | 100.00 |
| 2023-08 | 7,370 | 1,679 | 578 | 34.43 | 100.00 |
| 2023-09 | 7,023 | 1,261 | 509 | 40.36 | 100.00 |
| 2023-10 | 7,148 | 711 | 358 | 50.35 | 100.00 |
| 2023-11 | 5,375 | 472 | 250 | 52.97 | 100.00 |
| 2023-12 | 6,530 | 580 | 293 | 50.52 | 100.00 |
| 2024-01 | 5,442 | 728 | 431 | 59.20 | 100.00 |
| 2024-02 | 5,635 | 618 | 374 | 60.52 | 100.00 |
| 2024-03 | 6,283 | 0 | 0 | — | — |
| 2024-04 | 6,099 | 0 | 0 | — | — |
| 2024-05 | 6,862 | 0 | 0 | — | — |
| 2024-06 | 6,930 | 0 | 0 | — | — |
| 2024-07 | 7,977 | 0 | 0 | — | — |
| 2024-08 | 7,911 | 0 | 0 | — | — |
| 2024-09 | 8,365 | 0 | 0 | — | — |
| 2024-10 | 7,879 | 0 | 0 | — | — |
| 2024-11 | 7,057 | 0 | 0 | — | — |
| 2024-12 | 7,487 | 0 | 0 | — | — |
| 2025-01 | 7,139 | 0 | 0 | — | — |
| 2025-02 | 7,498 | 0 | 0 | — | — |
| 2025-03 | 9,596 | 165 | 35 | 21.21 | 100.00 |
| 2025-04 | 8,645 | 2,142 | 496 | 23.16 | 100.00 |
| 2025-05 | 9,675 | 1,854 | 527 | 28.43 | 100.00 |
| 2025-06 | 9,595 | 1,656 | 653 | 39.43 | 100.00 |
| 2025-07 | 10,599 | 1,522 | 664 | 43.63 | 100.00 |
| 2025-08 | 11,419 | 1,817 | 538 | 29.61 | 100.00 |
| 2025-09 | 11,890 | 1,744 | 852 | 48.85 | 100.00 |
| 2025-10 | 10,330 | 1,816 | 813 | 44.77 | 100.00 |
| 2025-11 | 10,385 | 1,919 | 920 | 47.94 | 100.00 |
| 2025-12 | 10,685 | 1,840 | 962 | 52.28 | 100.00 |
| 2026-01 | 10,854 | 1,987 | 1,052 | 52.94 | 100.00 |
| 2026-02 | 10,585 | 1,673 | 1,098 | 65.63 | 100.00 |
| 2026-03 | 12,568 | 1,841 | 1,275 | 69.26 | 100.00 |
| 2026-04 | 12,751 | 2,667 | 1,362 | 51.07 | 100.00 |
| 2026-05 | 13,817 | 3,231 | 1,613 | 49.92 | 100.00 |
| 2026-06 | 13,978 | 2,792 | 1,675 | 59.99 | 100.00 |
| 2026-07 | 15,777 | 2,720 | 1,564 | 57.50 | 100.00 |
| 2026-08 | 16,833 | 3,096 | 1,615 | 52.16 | 100.00 |


---


## 8. Feature-input map (§6.4)


| Feature family | Input | table.column | Type | Fill % | Status + note |
|---|---|---|---|---|---|
| Claim (L0) | Intimation date | fwa_g_node_claim.intimation_date | date | 100 | OK |
| | Admission date; expected admission / discharge | fwa_g_node_claim.doa, expected_doa, expected_dod, expected_date_of_admission | date | see schema card | OK |
| | Discharge date (stage 2, label-known date) | fwa_g_node_claim.dod (also date_of_discharge) | date | 100 on labelled | OK |
| | Pre-auth / estimate amount (stage 1) | fwa_g_node_claim.estimate_amount_raw | string | 100 / 99.99 (labelled) | **PROBLEM** — same value as the final claimed amount on 64,370 / 64,374 labelled claims; no separate stage-1 amount found |
| | Final bill claimed amount (stage 2) | fwa_g_node_claim.total_claimed_amount (+ claimed_amount_nonpositive) | decimal | 100 / 99.99 | OK — 9,779 claims ≤ 0, handling later |
| | Balance SI | — | — | — | **NOT AVAILABLE** (C-1 not done) |
| | ICD level 1, level 2, block, category | fwa_g_node_claim.icd_level1, icd_level2, icd_block, icd_category | string | see schema card | OK (intimation assumed) |
| | Claim category, treatment type, network status | fwa_g_node_claim.claim_category, treatment_type, network_status_raw (+ dm_claim_category, admission_type, room_catgeory_opted, pcs_code) | string | see schema card | OK |
| | Patient age | fwa_g_node_claim.age_candidate, age_at_intimation_from_dob | int | labelled claims only | OK — NULL for unlabelled claims |
| Policy (L0) | Term start, term end, issue date | fwa_g_node_policy_term.term_start, term_end, issue_date | date | 100 | OK |
| | Product, plan, variant, policy term, renewal years | product_code, plan_code, plan_name, policy_variant, policy_term, policy_num_renewal_years | string | see schema card | OK |
| | Business type, SI, STP/NSTP, pricing zone | business_type, sum_insured, stp_nstp, pricing_zone | mixed | stp_nstp ~100 | OK |
| | Members, family type | number_of_members, family_type | mixed | see schema card | OK |
| | Sourcing city / state | — | — | — | **NOT AVAILABLE** — vw_noc_ssrs city is customer city |
| | Customer city / state | fwa_g_node_policy_term.customer_city, customer_state | string | 99.01 | OK — current address |
| | Channel, sub-channel | new_channel, sub_channel | string | see schema card | OK |
| Member (L0) | Gender | fwa_g_node_member.gender | string | 99.97 | OK |
| | Relationship, is_proposer, is_payer | fwa_g_edge_member_policy.relationship_with_proposer, is_proposer, is_payer | mixed | see schema card | OK |
| | BMI | fwa_g_member_bmi.bmi_first (+ bmi_current audit) | double | 99.98 | OK — clean outside 10–70 |
| | PED / chronic versions | fwa_g_member_health_versions.pre_existing_disease, chronic_disease_type, updated_at | string / ts | PED 18.83 of version rows | OK — use first version; `updated_at` is likely a load date |
| | Smoking, height, weight | — | — | — | **NOT AVAILABLE** (ASK) |
| | DOB status | fwa_g_node_member.member_dob_status | string | 100 | OK — 8.5% CONFLICT |
| Hospital (L1) | Claim → hospital with date; city / state / pincode | fwa_g_edge_claim_hospital (event_date); fwa_g_node_hospital.city, state, pincode | — | 98.75–99.98 | OK — aggregator codes to review |
| Agent (L1) | Policy → seller with issue date | fwa_g_edge_policy_seller | — | 303,541 / 303,543 | OK |
| | Policies sold per seller per month | fwa_g_seller_exposure.n_policy_terms_issued | bigint | 100 | OK — house/aggregator codes dominate |
| | Claims on a seller's policies | claim → policy → seller (D07e) | — | 432,528 claims reach an agent | OK |
| Member (L1) | Claim → member with date; same-stay edge | fwa_g_edge_claim_member; fwa_g_edge_claim_same_stay | — | 432,137; 11,412 | OK — re-run T2 after D02b |
| Policy (L1) | Claim → policy term; member → policy term | fwa_g_edge_claim_policy; fwa_g_edge_member_policy | — | 431,936; 814,300 | OK |
| Agent × hospital (L1) | Same claim reaches both | claim_policy + policy_seller + claim_hospital | — | — | OK (path exists; not counted separately) |
| Hierarchy roll-up | reports_to edges with roles, channel | fwa_g_edge_hierarchy (REPORTS_TO), fwa_g_node_manager.role, sheets | — | 3,037 edges | **PROBLEM** — current mapping, not at issuance; no `source_type` / `skipped_roles` columns |
| | Seller → branch | fwa_g_edge_policy_branch (policy → branch) | — | 303,032 | PARTIAL — salesperson → branch edge not built |
| Earlier-fraud | y + intimation date + dod per labelled claim | fwa_g_label.y + fwa_g_node_claim.intimation_date, dod | — | 100 | OK |
| Communities | Seller–hospital claim counts by month | claim_policy + policy_seller + claim_hospital + intimation_date | — | — | OK (join path confirmed) |
| Split | Intimation month on every labelled claim | fwa_g_node_claim.intimation_date | date | 100 | **PROBLEM** — 12-month label gap; source changes over time |


---


## 9. ASK list and open questions


1. **Amounts by stage:** is there a separate pre-auth / initial estimate amount? Claimtab `estimate_amount_raw` equals the claimed amount on 64,370 / 64,374 labelled claims.
2. **Bill-head amounts:** are they written at final bill or after adjudication? They are 85.73% filled for y=1 vs 99.92% for y=0, and mostly 0 for y=1.
3. **Final-bill received date and pre-auth dates:** not found (C-3).
4. **Hierarchy timing:** B07 and C20 indicate the current mapping for every channel (≤ 0.3% of children have two parents). Is a historical hierarchy available?
5. **Banca seller:** should the FLS (`current_rm_code`) replace `agent_code` as the seller in HDFC BB, Axis BB and Private Banks?
6. **Agency RM level:** fill is 12.18%, and RM and ZM both have 15 distinct codes. Confirm the RM column is meaningful.
7. **Dummy / house seller codes (P-7):** confirm that 5100357 (Policy Bazaar), 5100003 (Direct Telesales) and the other channel codes should be treated as non-person sellers.
8. **Aggregator hospital codes:** OP2290157118, OP2286680358, HS2396214018 and OP2285987280 look like platforms, not hospitals. Keep them as hospital nodes or separate them?
9. **Health table timestamps:** is `dim_customer_health.meta_load_ts` a load date or a capture date? Is there a capture/valid-from date?
10. **Smoking, height and weight columns:** not confirmed.
11. **Label gap:** why are there no labels for Mar 2024 – Feb 2025? Should Jan–Feb 2022 (fraud-list only, 100% positive) stay in training?
12. **Degree outliers:** members with up to 557 claims and policy terms with up to 178 — data issue or genuine (e.g., OPD)?
13. **Balance SI (C-1):** still to check.


---


## 10. Problems / blockers


| Step | Problem | Status |
|---|---|---|
| FWA-G-C02 (Phase B, first version) | `[UNRESOLVED_COLUMN.WITH_SUGGESTION]` `policy_no` not found in `vw_noc_ssrs` | Replaced: city taken from `silver.dim_customer_address` (FWA-G-C02 / C02b, second version) |
| FWA-G-C02-CHK (first version) | `[TABLE_OR_VIEW_NOT_FOUND]` `fwa_g_policy_geo_v0` | Follows from the failure above; table not used |
| FWA-G-D02 (T2) | 174 claim → member dst orphans | D02b inserted 147 member nodes; **re-run D01 and D02** |
| FWA-G-D01 (T1) | Member count taken before D02b | Re-run expected to show 665,205 |
| FWA-G-D08 | 81 columns tagged ASK | Proposed tags in §7.1; update the card after review |


---


## 11. All SQL (execution order)


Cells are copied exactly as run from the exported notebooks, ordered by start time within each phase. Empty cells are dropped. Failed cells are kept with a one-line note.


### Phase A


No new fwa_g cells. Phase A reused the tested Phase 3 cells listed in §2 (`fwa_datapull`: FWA-PULL-01A/01B, 02, 03, 04, 05, FWA-SCOPE-01/02; `phase_3_datachecks`: FWA-P3-01).


### Phase B — notebook `fwa_checks_datapull_v2`


```sql
%sql
-- =====================================================================
-- fwa_g_build : enrichment cells for claim / policy / customer / agent side
-- Reuses fwa_datapull (claim_v0, policy_v0, member_v0, agent_v0).
-- Writes ONLY new fwa_g_* tables. Nothing in claim_v0/policy_v0/... is altered.
-- Window: 2022-01-01 .. 2026-09-01 (excl)  -> ga.fwa_pull_params_v0
-- Run order: B00 -> B01 -> C01 -> B02 -> B03 -> B04 -> C02 -> C03 -> B05 -> C04 -> B06 -> B07
-- Lines marked [VERIFY] depend on B00 output.
-- =====================================================================
```


```sql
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
```


```sql


 %sql
-- =====================================================================
-- 1. CLAIM SIDE : keep vw_claimtab spine, add claims_data_mart columns
-- =====================================================================


-- CHECK_ID: FWA-G-B01 | Claims data mart: join key and grain against claim_v0
-- sources : ga.claim_v0, ga.fwa_scope_claim_v1, gold.claims_data_mart [VERIFY name]
-- reuses  : new
WITH dm AS (
    SELECT NULLIF(TRIM(CAST(claim_id AS STRING)), '')            AS claim_id_s,
           NULLIF(UPPER(TRIM(CAST(claim_no AS STRING))), '')     AS claim_no
    FROM abhi_data_platform_prod.gold.claims_data_mart
),
by_id AS (SELECT claim_id_s, COUNT(*) AS n, COUNT(DISTINCT claim_no) AS nos FROM dm GROUP BY claim_id_s),
by_no AS (SELECT claim_no,   COUNT(*) AS n, COUNT(DISTINCT claim_id_s) AS ids FROM dm GROUP BY claim_no)
SELECT
    COUNT(*)                                              AS claims_in_claim_v0,
    COUNT_IF(i.claim_id_s IS NOT NULL)                    AS matched_on_claim_id,
    COUNT_IF(i.n > 1)                                     AS claim_id_with_multi_rows,
    COUNT_IF(i.nos > 1)                                   AS claim_id_with_multi_claim_no,
    COUNT_IF(n.claim_no IS NOT NULL)                      AS matched_on_claim_no,
    COUNT_IF(n.n > 1)                                     AS claim_no_with_multi_rows,
    COUNT_IF(n.ids > 1)                                   AS claim_no_with_multi_claim_id,
    COUNT_IF(s.claim_no IS NOT NULL)                      AS labelled_claims,
    COUNT_IF(s.claim_no IS NOT NULL AND i.claim_id_s IS NOT NULL) AS labelled_matched_on_claim_id
FROM abhi_bi_platform_prod.ga.claim_v0 c
LEFT JOIN by_id i ON TRIM(CAST(c.source_claim_id AS STRING)) = i.claim_id_s
LEFT JOIN by_no n ON c.claim_no = n.claim_no
LEFT JOIN abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s ON c.claim_no = s.claim_no;
-- Decide: if claim_id match >= claim_no match and multi_rows ~0 -> keep claim_id join in C01.
```


```sql
%sql


-- %sql
-- CHECK_ID: FWA-G-C01 | Claim enrichment from claims data mart (feature-mart columns)
-- sources : ga.claim_v0, gold.claims_data_mart
-- reuses  : FWA FEATURE MART.xlsx column list; fwa_datapull FWA-PULL-01A spine
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0
USING DELTA AS
WITH dm AS (
    SELECT
        NULLIF(TRIM(CAST(d.claim_id AS STRING)), '')        AS claim_id_s,
        NULLIF(UPPER(TRIM(CAST(d.claim_no AS STRING))), '') AS dm_claim_no,
        -- available_at = intimation
        d.admission_type, d.individual_family_floater, d.intermediary_category,
        d.benefit_name, d.claim_category AS dm_claim_category,
        d.hospital_caution_status, d.rohini_id, d.hospital_pin_code,
        d.insured_city, d.insured_state, d.policy_city, d.policy_pincode,
        d.gender AS dm_gender, d.relationship AS dm_relationship,
        d.room_catgeory_opted, d.bank_branch, d.bank_branch_code,
        d.uw_stp_nstp_n, d.policy_inception_date,
        d.expected_date_of_admission, d.pcs_code, d.pcs_description,
        -- available_at = final_bill
        d.date_of_discharge,
        d.total_claimed_amount,
        d.pkg_chrg_billed_amt, d.misc_chrg_billed_amt, d.invst_chrg_billed_amt,
        d.ot_charges_billed_amt, d.icu_charges_billed_amt, d.room_charges_billed_amt,
        d.ambulance_chrg_billed_amt, d.prof_fee_charg_billed_amt, d.med_cons_chrg_bil_amt,
        d.hospital_discount_amount,
        -- available_at = outcome (audit only, never a model input)
        d.total_approved_amount, d.actual_claim_status, d.claim_status AS dm_claim_status,
        d.repudiation_category, d.approved_date, d.claim_repudiation_date,
        d.finalclosuredate_date, d.lastaction_date,
        d.meta_load_ts AS dm_meta_load_ts
    FROM abhi_data_platform_prod.gold.claims_data_mart d
    INNER JOIN (SELECT DISTINCT TRIM(CAST(source_claim_id AS STRING)) AS k
                FROM abhi_bi_platform_prod.ga.claim_v0) ck
        ON TRIM(CAST(d.claim_id AS STRING)) = ck.k
    QUALIFY ROW_NUMBER() OVER (PARTITION BY TRIM(CAST(d.claim_id AS STRING))
                               ORDER BY d.meta_load_ts DESC NULLS LAST) = 1
)
SELECT
    c.claim_no,
    c.source_claim_id,
    dm.dm_claim_no IS NOT NULL                     AS dm_matched,
    COALESCE(dm.dm_claim_no = c.claim_no, FALSE)   AS dm_claim_no_agrees,
    dm.* EXCEPT (claim_id_s, dm_claim_no)
FROM abhi_bi_platform_prod.ga.claim_v0 c
LEFT JOIN dm ON TRIM(CAST(c.source_claim_id AS STRING)) = dm.claim_id_s;
```


```sql
%sql


-- %sql
-- CHECK_ID: FWA-G-B02 | C-2 amounts: fill and non-positive share by label (labelled scope)
-- sources : ga.fwa_g_claim_enrich_v0, ga.claim_v0, ga.fwa_scope_claim_v1
WITH base AS (
    SELECT s.discrepancy_label AS y,
           TRY_CAST(c.estimate_amount_raw AS DOUBLE) AS estimate_amt_claimtab,
           TRY_CAST(c.claim_amount_raw    AS DOUBLE) AS claim_amt_claimtab,
           CAST(e.total_claimed_amount  AS DOUBLE)   AS total_claimed_amount,
           CAST(e.total_approved_amount AS DOUBLE)   AS total_approved_amount,
           CAST(e.room_charges_billed_amt AS DOUBLE) AS room_charges_billed_amt,
           CAST(e.misc_chrg_billed_amt  AS DOUBLE)   AS misc_chrg_billed_amt,
           CAST(e.invst_chrg_billed_amt AS DOUBLE)   AS invst_chrg_billed_amt,
           CAST(e.prof_fee_charg_billed_amt AS DOUBLE) AS prof_fee_charg_billed_amt
    FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s
    JOIN abhi_bi_platform_prod.ga.claim_v0 c ON s.claim_no = c.claim_no
    LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0 e ON s.claim_no = e.claim_no
),
long AS (
    SELECT y, stack(8,
        'estimate_amt_claimtab', estimate_amt_claimtab,
        'claim_amt_claimtab',    claim_amt_claimtab,
        'total_claimed_amount',  total_claimed_amount,
        'total_approved_amount', total_approved_amount,
        'room_charges_billed_amt', room_charges_billed_amt,
        'misc_chrg_billed_amt',  misc_chrg_billed_amt,
        'invst_chrg_billed_amt', invst_chrg_billed_amt,
        'prof_fee_charg_billed_amt', prof_fee_charg_billed_amt) AS (amount_col, v)
    FROM base
)
SELECT amount_col, y, COUNT(*) AS claims,
       ROUND(100 * COUNT(v) / COUNT(*), 2)                     AS fill_pct,
       ROUND(100 * COUNT_IF(v <= 0) / NULLIF(COUNT(v), 0), 2)   AS nonpositive_pct_of_filled
FROM long GROUP BY amount_col, y ORDER BY amount_col, y;
```


```sql
%sql
-- =====================================================================
-- 2. POLICY SIDE : P-1 issuance row, P-3 STP/NSTP, P-4 city
-- =====================================================================




-- CHECK_ID: FWA-G-B03 | P-1 + P-3: what row did policy_v0 keep, and STP/NSTP values (claim-linked terms)
-- sources : ga.policy_v0
SELECT transaction_type, business_type, stp_nstp,
       COUNT(*) AS terms,
       COUNT_IF(referenced_by_pilot_claim) AS claim_linked_terms
FROM abhi_bi_platform_prod.ga.policy_v0
GROUP BY transaction_type, business_type, stp_nstp
ORDER BY terms DESC;
-- Read: P-1 is fine if transaction_type of the kept row is an issuance type (new business / renewal issue).
--       Any endorsement / cancellation type here = kept row is not the issuance row -> count it.
```


```sql
%sql


-- %sql
-- CHECK_ID: FWA-G-B04 | P-4: vw_noc_ssrs city - grain and what "city" means
-- sources : policy_mart.vw_noc_ssrs, gold.net_off_cancellation, ga.policy_v0
WITH ssrs AS (
    SELECT NULLIF(UPPER(TRIM(CAST(policy_number AS STRING))), '') AS policy_number,
           COUNT(*) AS ssrs_rows,
           COUNT(DISTINCT NULLIF(UPPER(TRIM(city)), '')) AS city_values,
           MAX(NULLIF(UPPER(TRIM(city)), '')) AS ssrs_city
    FROM abhi_bi_platform_prod.policy_mart.vw_noc_ssrs
    GROUP BY 1
),
noc_cust AS (
    SELECT NULLIF(UPPER(TRIM(CAST(policy_number AS STRING))), '') AS policy_number,
           MAX(NULLIF(UPPER(TRIM(permanent_city_name)), '')) AS permanent_city
    FROM abhi_data_platform_prod.gold.net_off_cancellation
    GROUP BY 1
),
pol AS (SELECT DISTINCT policy_number FROM abhi_bi_platform_prod.ga.policy_v0 WHERE referenced_by_pilot_claim)
SELECT COUNT(*) AS claim_linked_policy_numbers,
       COUNT_IF(s.policy_number IS NOT NULL) AS found_in_ssrs,
       COUNT_IF(s.ssrs_rows > 1)             AS multi_rows_in_ssrs,
       COUNT_IF(s.city_values > 1)           AS multi_city_values,
       COUNT_IF(s.ssrs_city IS NOT NULL)     AS city_filled,
       COUNT(DISTINCT s.ssrs_city)           AS distinct_cities,
       COUNT_IF(s.ssrs_city = n.permanent_city) AS ssrs_city_equals_customer_permanent_city
FROM pol p
LEFT JOIN ssrs s     ON p.policy_number = s.policy_number
LEFT JOIN noc_cust n ON p.policy_number = n.policy_number;
-- Read: if ssrs_city ~= permanent_city for most policies, it is CUSTOMER city, not sourcing city -> ASK.
```


```sql
%sql


-- CHECK_ID: FWA-G-C01-CHK | One row per claim + match rate
SELECT COUNT(*) AS rows, COUNT(DISTINCT claim_no) AS claims,
       COUNT_IF(dm_matched) AS dm_matched, COUNT_IF(dm_matched AND NOT dm_claim_no_agrees) AS claim_no_disagree
FROM abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0;
-- Expect rows = claims = 432,140
```


```sql
%sql


-- CHECK_ID: FWA-G-B02b | Are Claimtab estimate and claim amount the same value? (Phase 3 showed identical fill + 1,814 non-positive)
SELECT COUNT(*) AS labelled_claims,
       COUNT_IF(TRY_CAST(c.estimate_amount_raw AS DOUBLE) = TRY_CAST(c.claim_amount_raw AS DOUBLE)) AS estimate_equals_claim_amt,
       COUNT_IF(TRY_CAST(c.claim_amount_raw AS DOUBLE) = CAST(e.total_claimed_amount AS DOUBLE))    AS claim_amt_equals_dm_total_claimed
FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s
JOIN abhi_bi_platform_prod.ga.claim_v0 c ON s.claim_no = c.claim_no
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0 e ON s.claim_no = e.claim_no;
```


> **FAILED** — [UNRESOLVED_COLUMN.WITH_SUGGESTION] A column, variable, or function parameter with name `policy_no` cannot be resolved. Did you mean one of the following? [`policy_type`, `city`, `policy_tenure`, `Cir


```sql
%sql


-- CHECK_ID: FWA-G-C02 | Policy-term geography: sourcing city (ssrs) + customer city/state/pincode (NOC)
-- sources : ga.policy_v0, gold.net_off_cancellation, policy_mart.vw_noc_ssrs
-- reuses  : FWA-PULL-02 normalisation (policy_number upper/trim, policy_id bigint, term dates)
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_policy_geo_v0
USING DELTA AS
WITH terms AS (
    SELECT policy_number, policy_id, term_start, term_end
    FROM abhi_bi_platform_prod.ga.policy_v0
),
noc AS (
    SELECT NULLIF(UPPER(TRIM(CAST(n.policy_number AS STRING))), '') AS policy_number,
           TRY_CAST(n.policy_id AS BIGINT)         AS policy_id,
           TRY_CAST(n.policy_start_date AS DATE)   AS term_start,
           TRY_CAST(n.policy_end_date AS DATE)     AS term_end,
           NULLIF(UPPER(TRIM(n.permanent_city_name)), '')   AS cust_city,
           NULLIF(UPPER(TRIM(n.permanent_state_name)), '')  AS cust_state,
           NULLIF(TRIM(CAST(n.permanent_postal_code AS STRING)), '') AS cust_pincode
    FROM abhi_data_platform_prod.gold.net_off_cancellation n
    WHERE UPPER(TRIM(n.business_category)) = 'RETAIL BUSINESS'
),
noc_term AS (
    SELECT policy_number, policy_id, term_start, term_end,
           CASE WHEN COUNT(DISTINCT cust_city) = 1    THEN MAX(cust_city) END    AS customer_city,
           CASE WHEN COUNT(DISTINCT cust_state) = 1   THEN MAX(cust_state) END   AS customer_state,
           CASE WHEN COUNT(DISTINCT cust_pincode) = 1 THEN MAX(cust_pincode) END AS customer_pincode,
           COUNT(DISTINCT cust_city) AS customer_city_values
    FROM noc GROUP BY 1, 2, 3, 4
),
ssrs AS (
    SELECT NULLIF(UPPER(TRIM(CAST(POLICY_NUMBER AS STRING))), '') AS policy_number,
           CASE WHEN COUNT(DISTINCT NULLIF(UPPER(TRIM(city)), '')) = 1
                THEN MAX(NULLIF(UPPER(TRIM(city)), '')) END AS ssrs_city,
           COUNT(DISTINCT NULLIF(UPPER(TRIM(city)), '')) AS ssrs_city_values
    FROM abhi_bi_platform_prod.policy_mart.vw_noc_ssrs
    GROUP BY 1
)
SELECT t.*,
       s.ssrs_city,                 -- available_at = issuance; meaning pending B04 (sourcing vs customer)
       s.ssrs_city_values,          -- audit
       n.customer_city, n.customer_state, n.customer_pincode,  -- available_at = issuance
       n.customer_city_values       -- audit
FROM terms t
LEFT JOIN noc_term n
  ON t.policy_number = n.policy_number AND t.policy_id = n.policy_id
 AND t.term_start = n.term_start AND t.term_end = n.term_end
LEFT JOIN ssrs s ON t.policy_number = s.policy_number;
```


> **FAILED** — [TABLE_OR_VIEW_NOT_FOUND] The table or view `abhi_bi_platform_prod`.`ga`.`fwa_g_policy_geo_v0` cannot be found. Verify the spelling and correctness of the schema and catalog.
If you did not qualify th


```sql
%sql


-- CHECK_ID: FWA-G-C02-CHK | One row per term + fill
SELECT COUNT(*) AS rows,
       COUNT(DISTINCT policy_number, policy_id, term_start, term_end) AS terms,
       ROUND(100 * COUNT(ssrs_city) / COUNT(*), 2)     AS ssrs_city_fill_pct,
       ROUND(100 * COUNT(customer_city) / COUNT(*), 2) AS customer_city_fill_pct,
       COUNT_IF(ssrs_city_values > 1)     AS ssrs_city_conflicts,
       COUNT_IF(customer_city_values > 1) AS customer_city_conflicts
FROM abhi_bi_platform_prod.ga.fwa_g_policy_geo_v0;
-- Expect rows = terms = 4,187,528
```


```sql


%sql
-- =====================================================================
-- 3. CUSTOMER SIDE : member grain, current profile + health version dates
-- =====================================================================




-- CHECK_ID: FWA-G-C03 | Member profile: gender/occupation (dim_customer) + PED/chronic (dim_customer_health)
-- sources : ga.member_v0, ga.claim_v0, silver.dim_customer, silver.dim_customer_health
-- reuses  : user's active_base query, changed: roster = member_v0 (policy_id + member_code), not mapping_key_data on policy_number
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_profile_v0
USING DELTA AS
WITH roster AS (            -- every insured member on a term that has a scoped claim
    SELECT DISTINCT m.policy_id, m.member_code
    FROM abhi_bi_platform_prod.ga.member_v0 m
    INNER JOIN (SELECT DISTINCT matched_policy_id AS policy_id
                FROM abhi_bi_platform_prod.ga.claim_v0
                WHERE matched_policy_id IS NOT NULL) t
        ON m.policy_id = t.policy_id
),
cust AS (
    SELECT NULLIF(UPPER(TRIM(CAST(d.customer_code AS STRING))), '') AS member_code,
           COUNT(*) AS current_rows,
           COUNT(DISTINCT NULLIF(UPPER(TRIM(d.gender)), '')) AS gender_values,
           MAX(NULLIF(UPPER(TRIM(d.gender)), ''))            AS gender,
           MAX(d.occupation_description)                     AS occupation_description,
           MAX(d.marital_status_description)                 AS marital_status_description,
           MAX(d.annual_income)                              AS annual_income
    FROM abhi_data_platform_prod.silver.dim_customer d
    WHERE d.meta_is_current = TRUE
    GROUP BY 1
),
health_cur AS (             -- [VERIFY] customer_code exists in dim_customer_health (B00)
    SELECT TRY_CAST(h.policy_id AS BIGINT) AS policy_id,
           NULLIF(UPPER(TRIM(CAST(h.customer_code AS STRING))), '') AS member_code,
           concat_ws(', ', array_sort(collect_set(NULLIF(TRIM(h.pre_existing_disease), '')))) AS pre_existing_disease,
           concat_ws(', ', array_sort(collect_set(NULLIF(TRIM(h.chronic_disease_type), '')))) AS chronic_disease_type
    FROM abhi_data_platform_prod.silver.dim_customer_health h
    WHERE h.meta_is_current = TRUE
    GROUP BY 1, 2
),
health_ver AS (             -- all versions: when was health data first written? (M-2 leak check)
    SELECT TRY_CAST(h.policy_id AS BIGINT) AS policy_id,
           NULLIF(UPPER(TRIM(CAST(h.customer_code AS STRING))), '') AS member_code,
           COUNT(*)            AS health_versions,
           MIN(h.meta_load_ts) AS health_first_version_ts   -- [VERIFY] meta timestamp column name
    FROM abhi_data_platform_prod.silver.dim_customer_health h
    GROUP BY 1, 2
)
SELECT r.policy_id, r.member_code,
       c.gender, c.gender_values,                               -- issuance
       c.occupation_description, c.marital_status_description, c.annual_income,
       h.pre_existing_disease, h.chronic_disease_type,          -- use only if written before term start
       v.health_versions, v.health_first_version_ts,            -- audit
       COALESCE(c.current_rows, 0) AS customer_current_rows      -- audit
FROM roster r
LEFT JOIN cust c       ON r.member_code = c.member_code
LEFT JOIN health_cur h ON r.policy_id = h.policy_id AND r.member_code = h.member_code
LEFT JOIN health_ver v ON r.policy_id = v.policy_id AND r.member_code = v.member_code;
```


```sql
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
```


```sql
%sql
--Separate grain check:
SELECT COUNT(*), COUNT(DISTINCT policy_id, member_code) FROM abhi_bi_platform_prod.ga.fwa_g_member_profile_v0;
```


```sql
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
```


```sql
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
```


```sql
%sql


-- %sql
-- CHECK_ID: FWA-G-B06 | Fill per level per sheet (issued terms from 2022)
WITH t AS (
    SELECT CASE WHEN UPPER(TRIM(sub_channel)) = 'AXIS BANK BB' THEN 'AXIS_BB'
                WHEN UPPER(TRIM(sub_channel)) = 'HDFC BB'      THEN 'HDFC_BB'
                WHEN UPPER(TRIM(new_channel)) IN ('AGENCY', 'AGENCY PARTNERS') THEN 'AGENCY'
                WHEN UPPER(TRIM(new_channel)) = 'PRIVATE BANKS' THEN 'PRIVATE_BANK'
                ELSE 'CHANNEL_ONLY' END AS sheet,
           agent_code, zonal_manager_code, regional_manager_code, area_manager_code, bm_code, current_rm_code
    FROM abhi_bi_platform_prod.ga.agent_v0
    WHERE issued_in_pilot
),
long AS (
    SELECT sheet, stack(5,
        'zonal_manager_code',    NULLIF(UPPER(TRIM(CAST(zonal_manager_code AS STRING))), ''),
        'regional_manager_code', NULLIF(UPPER(TRIM(CAST(regional_manager_code AS STRING))), ''),
        'area_manager_code',     NULLIF(UPPER(TRIM(CAST(area_manager_code AS STRING))), ''),
        'bm_code',               NULLIF(UPPER(TRIM(CAST(bm_code AS STRING))), ''),
        'current_rm_code',       NULLIF(UPPER(TRIM(CAST(current_rm_code AS STRING))), '')) AS (code_column, code)
    FROM t
)
SELECT m.sheet, m.level_rank, m.role, m.code_column,
       COUNT(*) AS issued_terms,
       ROUND(100 * COUNT(l.code) / COUNT(*), 2) AS fill_pct,
       COUNT(DISTINCT l.code) AS distinct_codes
FROM long l
JOIN abhi_bi_platform_prod.ga.fwa_g_hierarchy_column_map m
  ON l.sheet = m.sheet AND l.code_column = m.code_column
GROUP BY 1, 2, 3, 4
ORDER BY 1, 2;
```


```sql
%sql




-- %sql
-- CHECK_ID: FWA-G-B07 | At issuance or current? Does a child code show >1 parent code across issue dates?
WITH t AS (
    SELECT CASE WHEN UPPER(TRIM(sub_channel)) = 'AXIS BANK BB' THEN 'AXIS_BB'
                WHEN UPPER(TRIM(sub_channel)) = 'HDFC BB'      THEN 'HDFC_BB'
                WHEN UPPER(TRIM(new_channel)) IN ('AGENCY', 'AGENCY PARTNERS') THEN 'AGENCY'
                WHEN UPPER(TRIM(new_channel)) = 'PRIVATE BANKS' THEN 'PRIVATE_BANK' END AS sheet,
           NULLIF(UPPER(TRIM(CAST(zonal_manager_code AS STRING))), '')    AS zm,
           NULLIF(UPPER(TRIM(CAST(regional_manager_code AS STRING))), '') AS rm,
           NULLIF(UPPER(TRIM(CAST(area_manager_code AS STRING))), '')     AS am,
           NULLIF(UPPER(TRIM(CAST(bm_code AS STRING))), '')               AS bm,
           NULLIF(UPPER(TRIM(CAST(current_rm_code AS STRING))), '')       AS fls
    FROM abhi_bi_platform_prod.ga.agent_v0
    WHERE issued_in_pilot
),
pairs AS (
    SELECT sheet, 'FLS->next' AS link, fls AS child, CASE WHEN sheet = 'AGENCY' THEN bm ELSE am END AS parent FROM t WHERE fls IS NOT NULL
    UNION ALL SELECT sheet, 'BM->AM', bm, am FROM t WHERE sheet = 'AGENCY' AND bm IS NOT NULL
    UNION ALL SELECT sheet, 'AM->RM', am, rm FROM t WHERE sheet IS NOT NULL AND am IS NOT NULL
    UNION ALL SELECT sheet, 'RM->ZM', rm, zm FROM t WHERE sheet = 'AGENCY' AND rm IS NOT NULL
),
per_child AS (
    SELECT sheet, link, child, COUNT(DISTINCT parent) AS parents
    FROM pairs WHERE parent IS NOT NULL GROUP BY 1, 2, 3
)
SELECT sheet, link, COUNT(*) AS child_codes,
       COUNT_IF(parents > 1) AS child_codes_with_multiple_parents,
       ROUND(100 * COUNT_IF(parents > 1) / COUNT(*), 2) AS pct_multiple_parents
FROM per_child GROUP BY 1, 2 ORDER BY 1, 2;
-- Read: clearly > 0 -> hierarchy stamped at issuance (good). ~0 -> likely today's mapping (Phase 3 ASK Q10).
-- STOP POINT: share C04 + B06 + B07 with Risheek before building reports_to edges / manager nodes.
```


```sql
%sql
-- =====================================================================
-- fwa_g_build : P-4 City - REPLACES FWA-G-B04 and FWA-G-C02 in fwa_g_enrich_v1.sql
-- Source now: silver.dim_customer_address (current address per customer_code)
-- vw_noc_ssrs and net_off_cancellation are no longer used for city.
-- Run order: G-B04 -> G-C02 -> G-C02-CHK -> G-C02b -> G-C02b-CHK
-- =====================================================================
```


```sql
%sql




-- %sql
-- CHECK_ID: FWA-G-B04 | dim_customer_address: rows per customer_code (does the filter give 1 row?)
-- sources : silver.dim_customer_address
WITH addr AS (
    SELECT NULLIF(UPPER(TRIM(CAST(customer_code AS STRING))), '') AS customer_code,
           NULLIF(LOWER(TRIM(state_name)), '')                     AS state_name,
           NULLIF(LOWER(TRIM(city_name)), '')                      AS city_name
    FROM abhi_data_platform_prod.silver.dim_customer_address
    WHERE meta_is_current = TRUE
      AND meta_effective_edate IS NULL
),
per_cust AS (
    SELECT customer_code,
           COUNT(*)                  AS addr_rows,
           COUNT(DISTINCT city_name) AS city_values
    FROM addr GROUP BY customer_code
)
SELECT COUNT(*)                     AS customers,
       COUNT_IF(customer_code IS NULL) AS null_customer_code,
       COUNT_IF(addr_rows > 1)      AS customers_with_multi_rows,
       COUNT_IF(city_values > 1)    AS customers_with_multi_city,
       COUNT_IF(city_values = 0)    AS customers_with_no_city
FROM per_cust;
-- Read: multi_rows > 0 but multi_city ~0 -> duplicates are harmless (same city).
--       multi_city > 0 -> C02 keeps city NULL for those and flags them (no guessing).
```


```sql
%sql


-- %sql
-- CHECK_ID: FWA-G-C02 | Member city/state: one row per (policy_id, member_code)
-- sources : ga.member_v0, ga.claim_v0, silver.dim_customer_address
-- reuses  : member roster logic from FWA-G-C03 (member_code = customer_code)
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_city_v0
USING DELTA AS
WITH roster AS (
    SELECT DISTINCT m.policy_id,
           NULLIF(UPPER(TRIM(CAST(m.member_code AS STRING))), '') AS member_code
    FROM abhi_bi_platform_prod.ga.member_v0 m
    INNER JOIN (SELECT DISTINCT matched_policy_id AS policy_id
                FROM abhi_bi_platform_prod.ga.claim_v0
                WHERE matched_policy_id IS NOT NULL) t
        ON m.policy_id = t.policy_id
),
addr AS (
    SELECT NULLIF(UPPER(TRIM(CAST(customer_code AS STRING))), '') AS customer_code,
           NULLIF(LOWER(TRIM(state_name)), '')                     AS state_name,
           NULLIF(LOWER(TRIM(city_name)), '')                      AS city_name
    FROM abhi_data_platform_prod.silver.dim_customer_address
    WHERE meta_is_current = TRUE
      AND meta_effective_edate IS NULL
),
addr_cust AS (
    SELECT customer_code,
           CASE WHEN COUNT(DISTINCT city_name)  = 1 THEN MAX(city_name)  END AS customer_city,
           CASE WHEN COUNT(DISTINCT state_name) = 1 THEN MAX(state_name) END AS customer_state,
           COUNT(DISTINCT city_name) AS city_values,      -- audit
           COUNT(*)                  AS addr_rows         -- audit
    FROM addr
    WHERE customer_code IS NOT NULL
    GROUP BY customer_code
)
SELECT r.policy_id,
       r.member_code,
       a.customer_city,              -- available_at = current address (not issuance-stamped)
       a.customer_state,
       COALESCE(a.city_values, 0) AS city_values,
       COALESCE(a.addr_rows, 0)   AS addr_rows,
       a.customer_code IS NOT NULL AS address_found
FROM roster r
LEFT JOIN addr_cust a ON r.member_code = a.customer_code;
```


```sql
%sql


-- %sql
-- CHECK_ID: FWA-G-C02-CHK | Grain + fill, and fill on labelled claims by label
SELECT 'all_members' AS scope, NULL AS y,
       COUNT(*) AS rows, COUNT(DISTINCT policy_id, member_code) AS keys,
       COUNT_IF(address_found) AS address_found,
       ROUND(100 * COUNT(customer_city) / COUNT(*), 2) AS city_fill_pct,
       COUNT_IF(city_values > 1) AS city_conflicts
FROM abhi_bi_platform_prod.ga.fwa_g_member_city_v0
UNION ALL
SELECT 'labelled_claims', s.discrepancy_label,
       COUNT(*), COUNT(DISTINCT s.claim_no),
       COUNT_IF(c.address_found),
       ROUND(100 * COUNT(c.customer_city) / COUNT(*), 2),
       COUNT_IF(c.city_values > 1)
FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_member_city_v0 c
  ON s.policy_id = c.policy_id
 AND UPPER(TRIM(CAST(s.member_code AS STRING))) = c.member_code
GROUP BY s.discrepancy_label
ORDER BY scope, y;
-- Expect all_members: rows = keys. labelled_claims: rows = keys (one row per claim).
```


```sql
%sql


-- %sql
-- CHECK_ID: FWA-G-C02b | Policy-term city: one city only if every member on the term shares it
-- sources : ga.fwa_g_member_city_v0
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_policy_city_v0
USING DELTA AS
SELECT policy_id,
       CASE WHEN COUNT(DISTINCT customer_city)  = 1 THEN MAX(customer_city)  END AS policy_city,
       CASE WHEN COUNT(DISTINCT customer_state) = 1 THEN MAX(customer_state) END AS policy_state,
       COUNT(*)                      AS members,
       COUNT(customer_city)          AS members_with_city,
       COUNT(DISTINCT customer_city) AS distinct_member_cities   -- audit: >1 = family split across cities
FROM abhi_bi_platform_prod.ga.fwa_g_member_city_v0
GROUP BY policy_id;
```


```sql
%sql


-- %sql
-- CHECK_ID: FWA-G-C02b-CHK | Grain + how often members disagree
SELECT COUNT(*) AS rows, COUNT(DISTINCT policy_id) AS policies,
       ROUND(100 * COUNT(policy_city) / COUNT(*), 2) AS policy_city_fill_pct,
       COUNT_IF(distinct_member_cities > 1)          AS policies_members_in_diff_cities
FROM abhi_bi_platform_prod.ga.fwa_g_policy_city_v0;
-- Expect rows = policies.
```


### Phase C — notebook `fwa_datapull_v2`


```sql
%sql
-- =====================================================================
-- fwa_g_build : PHASE C - raw graph-ready tables (playbook v2.5 §3)
-- Window   : 2022-01-01 .. 2026-09-01 (excl)   -> ga.fwa_pull_params_v0
-- Writes   : only abhi_bi_platform_prod.ga.fwa_g_*  (Phase 3 tables untouched)
-- Decisions applied (8 Dec):
--   * approved amount + bill-head breakdown + outcome columns  -> NOT pulled
--   * total_claimed_amount kept as-is (zero/negative handled later, flag only)
--   * PED / chronic kept in side table fwa_g_member_health_versions (not on nodes)
--   * hospital key = hospital_code ; city = dim_customer_address (fwa_g_member_city_v0)
--   * salesperson = agents only (managers after Risheek's OK on the map)
-- Run order: C01 .. C16, each followed by its -CHK cell.
-- =====================================================================
```


```sql
%sql


-- FWA-G-C01 | side table: label (labelled scope only)
-- sources : ga.fwa_scope_claim_v1, ga.fwa_label_audit_v0
-- window  : 2022-01-01 .. 2026-09-01
-- reuses  : fwa_datapull FWA-PULL-05 (precedence) + FWA-SCOPE-01 (scope)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_label
USING DELTA AS
SELECT s.claim_no,
       CAST(l.discrepancy_label AS INT) AS y,
       l.selected_label_source,
       l.label_resolution_status,
       l.valid_sources_disagree
FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1 s
JOIN abhi_bi_platform_prod.ga.fwa_label_audit_v0 l ON s.claim_no = l.claim_no;
```


```sql
%sql


-- %sql
-- FWA-G-C01-CHK | expect 64,374 rows = distinct; y1 = 27,864; y0 = 36,510
SELECT COUNT(*) AS rows, COUNT(DISTINCT claim_no) AS claims,
       COUNT_IF(y = 1) AS y1, COUNT_IF(y = 0) AS y0, COUNT_IF(y NOT IN (0, 1) OR y IS NULL) AS bad_y
FROM abhi_bi_platform_prod.ga.fwa_g_label;
```


```sql
%sql


-- %sql
-- FWA-G-C02 | node table: claims (all scoped claims, labelled or not)
-- sources : ga.claim_v0, ga.fwa_g_claim_enrich_v0, ga.fwa_phase3_scope_dq_v1, ga.fwa_g_label
-- window  : 2022-01-01 .. 2026-09-01
-- reuses  : fwa_datapull FWA-PULL-01A/01B ; fwa_checks_datapull_v2 FWA-G-C01 ; phase_3 FWA-P3-01 (age)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_claim
USING DELTA AS
WITH c AS (
    SELECT claim_no, source_claim_id, intimation_date,
           claim_term_start, claim_term_end, doa, dod, expected_doa, expected_dod,
           claim_category, treatment_type, network_status_raw,
           icd_level1, icd_level2, icd_block, icd_category, diagnosis,
           estimate_amount_raw, claim_amount_raw, claim_sum_insured_raw,
           hospital_code, rohini_claimtab_raw, policy_pincode_raw,
           member_code, matched_policy_id, matched_term_start, matched_term_end,
           claim_agent_code,                 -- audit
           term_match_status,                -- audit
           claim_source_rows_in_scope        -- audit
    FROM abhi_bi_platform_prod.ga.claim_v0
),
e AS (   -- claims data mart: approved / bill heads / outcome deliberately NOT selected
    SELECT claim_no,
           dm_matched,                                      -- audit
           admission_type, individual_family_floater, intermediary_category,
           benefit_name, dm_claim_category, hospital_caution_status,
           rohini_id, hospital_pin_code, insured_city, insured_state,
           dm_gender, dm_relationship, room_catgeory_opted,
           uw_stp_nstp_n, expected_date_of_admission, pcs_code, pcs_description,   -- intimation
           date_of_discharge,                                                      -- final_bill
           total_claimed_amount                                                    -- final_bill
    FROM abhi_bi_platform_prod.ga.fwa_g_claim_enrich_v0
),
a AS (   -- labelled claims only; NULL for unlabelled
    SELECT claim_no, patient_age_recorded, age_at_intimation_from_dob,
           age_candidate, age_source, age_disagreement_gt_1
    FROM abhi_bi_platform_prod.ga.fwa_phase3_scope_dq_v1
)
SELECT concat('Claim:', c.claim_no) AS id,
       c.*,
       e.* EXCEPT (claim_no),
       CAST(e.total_claimed_amount AS DOUBLE) <= 0 AS claimed_amount_nonpositive,  -- flag only, handle later
       a.* EXCEPT (claim_no),
       CASE WHEN l.claim_no IS NOT NULL THEN 1 ELSE 0 END AS is_labelled
FROM c
LEFT JOIN e ON c.claim_no = e.claim_no
LEFT JOIN a ON c.claim_no = a.claim_no
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_label l ON c.claim_no = l.claim_no;
```


```sql
%sql




-- %sql
-- FWA-G-C02-CHK | expect rows = ids = 432,140 ; labelled = 64,374
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids, SUM(is_labelled) AS labelled,
       COUNT_IF(dm_matched) AS dm_matched,
       COUNT_IF(claimed_amount_nonpositive) AS claimed_nonpositive,
       COUNT_IF(matched_policy_id IS NULL) AS no_policy_term,
       COUNT_IF(hospital_code IS NULL) AS no_hospital_code
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim;
```


```sql
%sql


-- %sql
-- FWA-G-C03 | node table: policy terms with >= 1 scoped claim (any issue year)
-- sources : ga.policy_v0, ga.claim_v0, ga.fwa_g_policy_city_v0
-- reuses  : fwa_datapull FWA-PULL-02 (issuance row: B03 showed all kept rows = transaction_type Policy)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_policy_term
USING DELTA AS
WITH t AS (
    SELECT DISTINCT policy_number, matched_policy_id AS policy_id,
           matched_term_start AS term_start, matched_term_end AS term_end
    FROM abhi_bi_platform_prod.ga.claim_v0
    WHERE matched_policy_id IS NOT NULL
),
p AS (
    SELECT policy_number, policy_id, term_start, term_end, issue_date, transaction_type,
           product_code, product_name, product_category, plan_code, plan_name, policy_variant,
           business_type, sum_insured, gross_premium, net_premium, number_of_members,
           policy_term, policy_num_renewal_years, family_type, pricing_zone,
           UPPER(TRIM(stp_nstp)) AS stp_nstp,
           new_channel, sub_channel, agent_code, advisor_code, branch_code,
           zonal_manager_code, regional_manager_code, area_manager_code, bm_code, current_rm_code,
           end_date_variants_for_same_start            -- audit
    FROM abhi_bi_platform_prod.ga.policy_v0
),
g AS (
    SELECT policy_id, policy_city AS customer_city, policy_state AS customer_state,
           distinct_member_cities                        -- audit
    FROM abhi_bi_platform_prod.ga.fwa_g_policy_city_v0
)
SELECT concat('PolicyTerm:', CAST(p.policy_id AS STRING), '|',
              CAST(p.term_start AS STRING), '|', CAST(p.term_end AS STRING)) AS id,
       p.*,
       g.customer_city, g.customer_state, g.distinct_member_cities
FROM t
JOIN p ON t.policy_number = p.policy_number AND t.policy_id = p.policy_id
      AND t.term_start = p.term_start AND t.term_end = p.term_end
LEFT JOIN g ON p.policy_id = g.policy_id;
```


```sql
%sql


-- %sql
-- FWA-G-C03-CHK | rows = ids ; terms in claim_v0 = rows
SELECT (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS rows,
       (SELECT COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS ids,
       (SELECT COUNT(DISTINCT matched_policy_id, matched_term_start, matched_term_end)
          FROM abhi_bi_platform_prod.ga.claim_v0 WHERE matched_policy_id IS NOT NULL) AS claim_linked_terms,
       (SELECT COUNT_IF(transaction_type IS NULL OR UPPER(TRIM(transaction_type)) <> 'POLICY')
          FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS non_issuance_rows;
```


```sql
%sql


-- %sql
-- FWA-G-C04 | node table: members on terms with a scoped claim
-- sources : ga.member_v0, ga.fwa_g_node_policy_term, ga.fwa_g_member_profile_v0, ga.fwa_g_member_city_v0
-- reuses  : fwa_datapull FWA-PULL-03 ; phase_3 member_dob_status rule ; fwa_checks_datapull_v2 C03 / C02
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_member
USING DELTA AS
WITH r AS (
    SELECT m.member_code,
           MAX(m.dob_values)                                    AS dob_values,
           COUNT_IF(m.birth_date IS NOT NULL)                   AS rows_with_dob
    FROM abhi_bi_platform_prod.ga.member_v0 m
    JOIN (SELECT DISTINCT policy_id FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) t
      ON m.policy_id = t.policy_id
    GROUP BY m.member_code
),
g AS (
    SELECT member_code, MAX(gender) AS gender, MAX(gender_values) AS gender_values
    FROM abhi_bi_platform_prod.ga.fwa_g_member_profile_v0
    GROUP BY member_code
),
city AS (
    SELECT member_code, MAX(customer_city) AS customer_city, MAX(customer_state) AS customer_state
    FROM abhi_bi_platform_prod.ga.fwa_g_member_city_v0
    GROUP BY member_code          -- address is per customer_code, same on every policy
)
SELECT concat('Member:', r.member_code) AS id,
       r.member_code,
       g.gender,                                                   -- issuance
       CASE WHEN r.dob_values > 1 THEN 'CONFLICT'
            WHEN r.rows_with_dob = 0 THEN 'MISSING' ELSE 'OK' END AS member_dob_status,
       city.customer_city, city.customer_state,                    -- current address
       g.gender_values                                             -- audit
FROM r
LEFT JOIN g    ON r.member_code = g.member_code
LEFT JOIN city ON r.member_code = city.member_code;
```


```sql
%sql


-- %sql
-- FWA-G-C05 | node table: hospitals (key = hospital_code)
-- sources : ga.claim_v0
-- reuses  : fwa_datapull FWA-PULL-01A hospital columns (Phase 3 ROHINI-first key NOT reused)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_hospital
USING DELTA AS
WITH h AS (
    SELECT hospital_code, intimation_date,
           NULLIF(TRIM(hospital_name), '')                     AS hospital_name,
           NULLIF(TRIM(rohini_claimtab_raw), '')               AS rohini,
           NULLIF(LOWER(TRIM(hospital_city_raw)), '')          AS city,
           NULLIF(LOWER(TRIM(hospital_state_raw)), '')         AS state,
           NULLIF(TRIM(CAST(hospital_pincode_raw AS STRING)), '') AS pincode
    FROM abhi_bi_platform_prod.ga.claim_v0
    WHERE hospital_code IS NOT NULL
),
top_val AS (   -- most frequent value per column (ties -> smallest value)
    SELECT hospital_code, col, val FROM (
        SELECT hospital_code, col, val,
               ROW_NUMBER() OVER (PARTITION BY hospital_code, col ORDER BY COUNT(*) DESC, val) AS rn
        FROM h LATERAL VIEW stack(5, 'name', hospital_name, 'rohini', rohini, 'city', city,
                                     'state', state, 'pincode', pincode) s AS col, val
        WHERE val IS NOT NULL
        GROUP BY hospital_code, col, val
    ) WHERE rn = 1
),
base AS (
    SELECT hospital_code, MIN(intimation_date) AS first_claim_date, COUNT(*) AS n_claims,
           COUNT(DISTINCT rohini) AS rohini_values                 -- audit
    FROM h GROUP BY hospital_code
)
SELECT concat('Hospital:', b.hospital_code) AS id,
       b.hospital_code,
       MAX(CASE WHEN t.col = 'name'    THEN t.val END) AS hospital_name,
       MAX(CASE WHEN t.col = 'rohini'  THEN t.val END) AS rohini,
       MAX(CASE WHEN t.col = 'city'    THEN t.val END) AS city,
       MAX(CASE WHEN t.col = 'state'   THEN t.val END) AS state,
       MAX(CASE WHEN t.col = 'pincode' THEN t.val END) AS pincode,
       b.first_claim_date, b.n_claims, b.rohini_values
FROM base b LEFT JOIN top_val t ON b.hospital_code = t.hospital_code
GROUP BY b.hospital_code, b.first_claim_date, b.n_claims, b.rohini_values;
```


```sql
%sql


-- %sql
-- FWA-G-C05-CHK
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       ROUND(100 * COUNT(rohini) / COUNT(*), 2) AS rohini_fill_pct,
       ROUND(100 * COUNT(city) / COUNT(*), 2) AS city_fill_pct,
       COUNT_IF(rohini_values > 1) AS codes_with_multi_rohini
FROM abhi_bi_platform_prod.ga.fwa_g_node_hospital;
```


```sql
%sql




-- %sql
-- FWA-G-C04-CHK | rows = ids ; fills
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       ROUND(100 * COUNT(gender) / COUNT(*), 2) AS gender_fill_pct,
       ROUND(100 * COUNT(customer_city) / COUNT(*), 2) AS city_fill_pct,
       COUNT_IF(member_dob_status = 'CONFLICT') AS dob_conflict,
       COUNT_IF(member_dob_status = 'MISSING') AS dob_missing
FROM abhi_bi_platform_prod.ga.fwa_g_node_member;
```


```sql
%sql




-- %sql
-- FWA-G-C06 | node table: salesperson - AGENTS ONLY (managers after map OK)
-- sources : ga.policy_v0 (issuance rows from 2022 + claim-linked terms)
-- reuses  : fwa_datapull FWA-PULL-02 agent_code normalisation
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_salesperson
USING DELTA AS
WITH p AS (
    SELECT agent_code, issue_date, new_channel, sub_channel
    FROM abhi_bi_platform_prod.ga.policy_v0
    WHERE agent_code IS NOT NULL
      AND (issued_in_pilot OR referenced_by_pilot_claim)
),
ch AS (   -- most frequent channel per agent
    SELECT agent_code, new_channel, sub_channel FROM (
        SELECT agent_code, new_channel, sub_channel,
               ROW_NUMBER() OVER (PARTITION BY agent_code ORDER BY COUNT(*) DESC, new_channel, sub_channel) AS rn
        FROM p GROUP BY agent_code, new_channel, sub_channel
    ) WHERE rn = 1
)
SELECT concat('SalesPerson:', p.agent_code) AS id,
       p.agent_code AS code,
       'AGENT' AS role,
       ch.new_channel, ch.sub_channel,
       CAST(NULL AS STRING) AS name,                  -- NOT FOUND in policy_v0; ASK
       TRUE AS is_agent,
       'CODE' AS key_type,
       MIN(p.issue_date) AS first_seen_date,
       MAX(p.issue_date) AS last_seen_date,
       COUNT(DISTINCT p.new_channel) AS channel_values   -- audit
FROM p JOIN ch ON p.agent_code = ch.agent_code
GROUP BY p.agent_code, ch.new_channel, ch.sub_channel;
```


```sql
%sql


-- %sql
-- FWA-G-C07 | node table: branch
-- sources : ga.policy_v0
-- reuses  : new (branch name / city NOT FOUND in pulled columns; ASK)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_branch
USING DELTA AS
SELECT concat('Branch:', b) AS id, b AS branch_code,
       MIN(issue_date) AS first_seen_date, COUNT(*) AS n_policy_terms
FROM (SELECT NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '') AS b, issue_date
      FROM abhi_bi_platform_prod.ga.policy_v0
      WHERE issued_in_pilot OR referenced_by_pilot_claim)
WHERE b IS NOT NULL
GROUP BY b;


-- %sql
-- FWA-G-C07-CHK
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids FROM abhi_bi_platform_prod.ga.fwa_g_node_branch;
```






```sql
%sql
-- =====================================================================
-- EDGES (check orphans after each)
-- =====================================================================


-- %sql
-- FWA-G-C08 | edge: Claim -> Member
-- sources : ga.fwa_g_node_claim
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_claim_member
USING DELTA AS
SELECT id AS src, concat('Member:', member_code) AS dst,
       'CLAIM_MEMBER' AS edge_type, intimation_date AS event_date
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
WHERE member_code IS NOT NULL;
```


```sql
%sql




-- %sql
-- FWA-G-C08-CHK | orphans
SELECT COUNT(*) AS edges,
       COUNT_IF(m.id IS NULL) AS dst_orphans,
       COUNT(DISTINCT e.src) AS claims_with_edge
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_member m ON e.dst = m.id;
-- dst_orphans > 0 = members of claims whose term did not resolve (not on roster). Report count.
```


```sql
%sql


-- %sql
-- FWA-G-C09 | edge: Claim -> PolicyTerm
-- sources : ga.fwa_g_node_claim
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy
USING DELTA AS
SELECT id AS src,
       concat('PolicyTerm:', CAST(matched_policy_id AS STRING), '|',
              CAST(matched_term_start AS STRING), '|', CAST(matched_term_end AS STRING)) AS dst,
       'CLAIM_POLICY' AS edge_type, intimation_date AS event_date, term_match_status
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
WHERE matched_policy_id IS NOT NULL;
```


```sql
%sql


-- %sql
-- FWA-G-C09-CHK
SELECT COUNT(*) AS edges, COUNT_IF(p.id IS NULL) AS dst_orphans
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_policy_term p ON e.dst = p.id;
```


```sql
%sql




-- %sql
-- FWA-G-C10 | edge: Claim -> Hospital
-- sources : ga.fwa_g_node_claim
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital
USING DELTA AS
SELECT id AS src, concat('Hospital:', hospital_code) AS dst,
       'CLAIM_HOSPITAL' AS edge_type, intimation_date AS event_date
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
WHERE hospital_code IS NOT NULL;
```


```sql
%sql


-- %sql
-- FWA-G-C10-CHK
SELECT COUNT(*) AS edges, COUNT_IF(h.id IS NULL) AS dst_orphans
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_hospital h ON e.dst = h.id;
```


```sql
%sql


-- %sql
-- FWA-G-C11 | edge: Member -> PolicyTerm
-- sources : ga.member_v0, ga.fwa_g_node_policy_term
-- reuses  : fwa_datapull FWA-PULL-03 (is_proposer, is_payer, relationship_with_proposer)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_member_policy
USING DELTA AS
SELECT concat('Member:', m.member_code) AS src, t.id AS dst,
       'MEMBER_POLICY' AS edge_type, t.term_start AS event_date,
       m.relationship_with_proposer, m.is_proposer, m.is_payer
FROM abhi_bi_platform_prod.ga.member_v0 m
JOIN abhi_bi_platform_prod.ga.fwa_g_node_policy_term t ON m.policy_id = t.policy_id;
```


```sql
%sql




-- %sql
-- FWA-G-C11-CHK | orphans both sides ; one edge per (member, term)
SELECT COUNT(*) AS edges, COUNT(DISTINCT src, dst) AS distinct_pairs,
       COUNT_IF(m.id IS NULL) AS src_orphans
FROM abhi_bi_platform_prod.ga.fwa_g_edge_member_policy e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_member m ON e.src = m.id;
-- edges > distinct_pairs => policy_id spans >1 term in node table -> report, do not DISTINCT away.
```


```sql
%sql






-- %sql
-- FWA-G-C06-CHK
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       COUNT_IF(channel_values > 1) AS agents_in_multiple_channels
FROM abhi_bi_platform_prod.ga.fwa_g_node_salesperson;
```


```sql
%sql


-- %sql
-- FWA-G-C12 | edge: PolicyTerm -> SalesPerson (agent)
-- sources : ga.fwa_g_node_policy_term
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller
USING DELTA AS
SELECT id AS src, concat('SalesPerson:', agent_code) AS dst,
       'POLICY_SELLER' AS edge_type, issue_date AS event_date,
       'AGENT' AS seller_role
FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
WHERE agent_code IS NOT NULL;
```


```sql
%sql


-- %sql
-- FWA-G-C12-CHK
SELECT COUNT(*) AS edges, COUNT_IF(s.id IS NULL) AS dst_orphans,
       (SELECT COUNT_IF(agent_code IS NULL) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS terms_without_agent
FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.dst = s.id;
```


```sql
%sql




-- %sql
-- FWA-G-C13 | edge: Claim (later) -> Claim (earlier), same member + hospital_code + doa
-- sources : ga.fwa_g_node_claim
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay
USING DELTA AS
WITH c AS (
    SELECT id, member_code, hospital_code, doa, intimation_date,
           LAG(id) OVER (PARTITION BY member_code, hospital_code, doa
                         ORDER BY intimation_date, claim_no) AS prev_id
    FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
    WHERE member_code IS NOT NULL AND hospital_code IS NOT NULL AND doa IS NOT NULL
)
SELECT id AS src, prev_id AS dst, 'CLAIM_SAME_STAY' AS edge_type, intimation_date AS event_date
FROM c WHERE prev_id IS NOT NULL;
-- Links each claim to the immediately previous claim of the same stay (chain, not all pairs).
```


```sql
%sql




-- %sql
-- FWA-G-C13-CHK
SELECT COUNT(*) AS edges, COUNT(DISTINCT src) AS later_claims,
       COUNT_IF(src = dst) AS self_loops
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay;
```


```sql
%sql
-- =====================================================================
-- SIDE TABLES
-- =====================================================================


-- %sql
-- FWA-G-C14 | side: seller exposure (all issuance rows from 2022, incl. claim-free)
-- sources : ga.policy_v0
-- reuses  : fwa_datapull FWA-PULL-04 issued_in_pilot
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_seller_exposure
USING DELTA AS
SELECT agent_code AS seller_code,
       DATE_TRUNC('MONTH', issue_date) AS issue_month,
       business_type, new_channel, sub_channel,
       NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '') AS branch_code,
       COUNT(*) AS n_policy_terms_issued,
       SUM(TRY_CAST(number_of_members AS INT)) AS n_members_insured   -- from NOC number_of_members
FROM abhi_bi_platform_prod.ga.policy_v0
WHERE issued_in_pilot AND agent_code IS NOT NULL
GROUP BY 1, 2, 3, 4, 5, 6;
```


```sql
%sql


-- %sql
-- FWA-G-C14-CHK | total = issued terms with agent ; every seller in salesperson nodes
SELECT (SELECT SUM(n_policy_terms_issued) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure) AS exposure_terms,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot AND agent_code IS NOT NULL) AS issued_terms_with_agent,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot AND agent_code IS NULL) AS issued_terms_no_agent,
       (SELECT COUNT(DISTINCT e.seller_code) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure e
          LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.seller_code = s.code
         WHERE s.code IS NULL) AS sellers_missing_in_nodes;
```


```sql
%sql




-- %sql
-- FWA-G-C15 | side: member health versions (PED / chronic - kept, low fill, modelling later)
-- sources : silver.dim_customer_health, ga.fwa_g_node_member, ga.fwa_g_node_policy_term
-- reuses  : fwa_checks_datapull_v2 FWA-G-C03 (customer_code, meta_load_ts confirmed)
-- run     : <date time>
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_health_versions
USING DELTA AS
WITH keys AS (
    SELECT DISTINCT m.member_code, t.policy_id
    FROM abhi_bi_platform_prod.ga.member_v0 m
    JOIN abhi_bi_platform_prod.ga.fwa_g_node_policy_term t ON m.policy_id = t.policy_id
)
SELECT k.member_code,
       k.policy_id,
       NULLIF(TRIM(h.pre_existing_disease), '')  AS pre_existing_disease,
       NULLIF(TRIM(h.chronic_disease_type), '')  AS chronic_disease_type,
       h.meta_load_ts                             AS updated_at,      -- as stored
       h.meta_is_current,
       'silver.dim_customer_health'               AS source_table
FROM abhi_data_platform_prod.silver.dim_customer_health h
JOIN keys k
  ON TRY_CAST(h.policy_id AS BIGINT) = k.policy_id
 AND NULLIF(UPPER(TRIM(CAST(h.customer_code AS STRING))), '') = k.member_code;
-- BMI / height / weight / smoking columns: not confirmed yet -> ASK (do not guess names).
```


```sql
%sql


-- %sql
-- FWA-G-C15-CHK
SELECT COUNT(*) AS version_rows,
       COUNT(DISTINCT member_code, policy_id) AS member_terms,
       COUNT_IF(meta_is_current) AS current_rows,
       ROUND(100 * COUNT(pre_existing_disease) / COUNT(*), 2) AS ped_fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_member_health_versions;
```


```sql
%sql


-- %sql
-- FWA-G-C16 | T1 summary: row count vs distinct id for every node table + edge counts
SELECT 'fwa_g_node_claim' AS t, COUNT(*) AS rows, COUNT(DISTINCT id) AS ids FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
UNION ALL SELECT 'fwa_g_node_policy_term', COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
UNION ALL SELECT 'fwa_g_node_member',      COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_member
UNION ALL SELECT 'fwa_g_node_hospital',    COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_hospital
UNION ALL SELECT 'fwa_g_node_salesperson', COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_salesperson
UNION ALL SELECT 'fwa_g_node_branch',      COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_branch
UNION ALL SELECT 'fwa_g_edge_claim_member',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member
UNION ALL SELECT 'fwa_g_edge_claim_policy',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy
UNION ALL SELECT 'fwa_g_edge_claim_hospital', COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital
UNION ALL SELECT 'fwa_g_edge_member_policy',  COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_member_policy
UNION ALL SELECT 'fwa_g_edge_policy_seller',  COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller
UNION ALL SELECT 'fwa_g_edge_claim_same_stay',COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay
UNION ALL SELECT 'fwa_g_seller_exposure',     SUM(n_policy_terms_issued), NULL FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure
UNION ALL SELECT 'fwa_g_label',               COUNT(*), COUNT(DISTINCT claim_no) FROM abhi_bi_platform_prod.ga.fwa_g_label
UNION ALL SELECT 'fwa_g_member_health_versions', COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_member_health_versions;
```


```sql
%sql
-- =====================================================================
-- fwa_g_build : PHASE C add-on (C17..C24) - run AFTER C01..C16 (all passed)
--   1. Manager hierarchy (SHEET_CONFIGS, approved)      -> C17..C20
--   2. Branch code + branch_name from NOC              -> C21..C22
--   3. Member-level BMI (dim_customer_health.bmi)       -> C23..C24
-- Writes only ga.fwa_g_*. Join key to NOC = policy_id (policy_id is unique per
-- term in fwa_g_node_policy_term: C11 edges = distinct pairs).
-- =====================================================================
```


```sql
%sql


-- %sql
-- FWA-G-C17 | side: NOC names per claim-linked term (issuance row only)
-- sources : gold.net_off_cancellation, ga.fwa_g_node_policy_term
-- reuses  : B03 (kept row = transaction_type 'Policy')
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_noc_names_v0
USING DELTA AS
WITH n AS (
    SELECT TRY_CAST(n.policy_id AS BIGINT) AS policy_id,
           NULLIF(UPPER(TRIM(CAST(n.branch_code AS STRING))), '')  AS branch_code,
           NULLIF(TRIM(n.branch_name), '')                         AS branch_name,
           NULLIF(TRIM(n.zonal_manager), '')                       AS zonal_manager,
           NULLIF(TRIM(n.regional_manager), '')                    AS regional_manager,
           NULLIF(TRIM(n.area_manager), '')                        AS area_manager,
           NULLIF(TRIM(n.branch_manager), '')                      AS branch_manager,
           NULLIF(TRIM(n.current_rm_name), '')                     AS current_rm_name,
           NULLIF(TRIM(n.agent_name), '')                          AS agent_name
    FROM abhi_data_platform_prod.gold.net_off_cancellation n
    WHERE UPPER(TRIM(n.transaction_type)) = 'POLICY'
)
SELECT t.policy_id,
       MAX(n.branch_code) AS branch_code, MAX(n.branch_name) AS branch_name,
       MAX(n.zonal_manager) AS zonal_manager, MAX(n.regional_manager) AS regional_manager,
       MAX(n.area_manager) AS area_manager, MAX(n.branch_manager) AS branch_manager,
       MAX(n.current_rm_name) AS current_rm_name, MAX(n.agent_name) AS agent_name,
       COUNT(n.policy_id) AS noc_rows,                                   -- audit
       COUNT(DISTINCT n.branch_name) AS branch_name_values,              -- audit
       COUNT(DISTINCT n.current_rm_name) AS rm_name_values               -- audit
FROM (SELECT DISTINCT policy_id FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) t
LEFT JOIN n ON t.policy_id = n.policy_id
GROUP BY t.policy_id;
```


```sql
%sql


-- %sql
-- FWA-G-C17-CHK | one row per policy_id ; match + conflicts
SELECT COUNT(*) AS rows, COUNT(DISTINCT policy_id) AS policy_ids,
       COUNT_IF(noc_rows = 0) AS not_in_noc,
       COUNT_IF(noc_rows > 1) AS multi_noc_rows,
       COUNT_IF(branch_name_values > 1) AS branch_name_conflicts,
       COUNT_IF(rm_name_values > 1)     AS rm_name_conflicts,
       ROUND(100 * COUNT(branch_name) / COUNT(*), 2)     AS branch_name_fill_pct,
       ROUND(100 * COUNT(current_rm_name) / COUNT(*), 2) AS rm_name_fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_noc_names_v0;
-- Expect rows = policy_ids = 303,543. Conflicts > 0 -> MAX() picked one; report count.
```


```sql
%sql


-- %sql
-- FWA-G-C18 | long table: one row per (policy term, hierarchy level) per SHEET_CONFIGS
-- sources : ga.fwa_g_node_policy_term, ga.fwa_g_noc_names_v0, ga.fwa_g_hierarchy_column_map
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0
USING DELTA AS
WITH t AS (
    SELECT p.id AS term_id, p.policy_id, p.issue_date,
           CASE WHEN UPPER(TRIM(p.sub_channel)) = 'AXIS BANK BB' THEN 'AXIS_BB'
                WHEN UPPER(TRIM(p.sub_channel)) = 'HDFC BB'      THEN 'HDFC_BB'
                WHEN UPPER(TRIM(p.new_channel)) IN ('AGENCY', 'AGENCY PARTNERS') THEN 'AGENCY'
                WHEN UPPER(TRIM(p.new_channel)) = 'PRIVATE BANKS' THEN 'PRIVATE_BANK'
                ELSE 'CHANNEL_ONLY' END AS sheet,
           NULLIF(UPPER(TRIM(CAST(p.zonal_manager_code    AS STRING))), '') AS zonal_manager_code,
           NULLIF(UPPER(TRIM(CAST(p.regional_manager_code AS STRING))), '') AS regional_manager_code,
           NULLIF(UPPER(TRIM(CAST(p.area_manager_code     AS STRING))), '') AS area_manager_code,
           NULLIF(UPPER(TRIM(CAST(p.bm_code               AS STRING))), '') AS bm_code,
           NULLIF(UPPER(TRIM(CAST(p.current_rm_code       AS STRING))), '') AS current_rm_code,
           n.zonal_manager, n.regional_manager, n.area_manager, n.branch_manager, n.current_rm_name
    FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term p
    LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_noc_names_v0 n ON p.policy_id = n.policy_id
),
long AS (
    SELECT term_id, issue_date, sheet, s.code_column, s.code, s.name
    FROM t LATERAL VIEW stack(5,
        'zonal_manager_code',    zonal_manager_code,    zonal_manager,
        'regional_manager_code', regional_manager_code, regional_manager,
        'area_manager_code',     area_manager_code,     area_manager,
        'bm_code',               bm_code,               branch_manager,
        'current_rm_code',       current_rm_code,       current_rm_name) s AS code_column, code, name
)
SELECT l.term_id, l.issue_date, l.sheet, m.level_rank, m.role, l.code, l.name
FROM long l
JOIN abhi_bi_platform_prod.ga.fwa_g_hierarchy_column_map m
  ON l.sheet = m.sheet AND l.code_column = m.code_column
WHERE l.code IS NOT NULL;
-- CHANNEL_ONLY terms produce no rows (no person levels by design).
```


```sql
%sql


-- %sql
-- FWA-G-C18-CHK | terms with each level, by sheet
SELECT sheet, level_rank, role, COUNT(DISTINCT term_id) AS terms, COUNT(DISTINCT code) AS codes,
       ROUND(100 * COUNT(name) / COUNT(*), 2) AS name_fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0
GROUP BY 1, 2, 3 ORDER BY 1, 2;
```


```sql
%sql


-- %sql
-- FWA-G-C19 | node table: managers + FLS (salesperson nodes, key = role-scoped code)
-- sources : ga.fwa_g_term_hierarchy_v0
-- id uses role prefix so an RM code and an AM code never collide.
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_manager
USING DELTA AS
WITH nm AS (   -- most frequent name per (role, code)
    SELECT role, code, name FROM (
        SELECT role, code, name,
               ROW_NUMBER() OVER (PARTITION BY role, code ORDER BY COUNT(*) DESC, name) AS rn
        FROM abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0
        WHERE name IS NOT NULL
        GROUP BY role, code, name
    ) WHERE rn = 1
)
SELECT concat('SalesPerson:', h.role, ':', h.code) AS id,
       h.code, h.role,
       nm.name,
       MIN(h.level_rank) AS level_rank,
       concat_ws(',', array_sort(collect_set(h.sheet))) AS sheets,
       MIN(h.issue_date) AS first_seen_date,
       MAX(h.issue_date) AS last_seen_date,
       COUNT(DISTINCT h.term_id) AS n_claim_linked_terms,
       COUNT(DISTINCT h.name) AS name_values                       -- audit
FROM abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0 h
LEFT JOIN nm ON h.role = nm.role AND h.code = nm.code
GROUP BY h.role, h.code, nm.name;
```


```sql
%sql


-- %sql
-- FWA-G-C19-CHK
SELECT role, COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       ROUND(100 * COUNT(name) / COUNT(*), 2) AS name_fill_pct,
       COUNT_IF(name_values > 1) AS codes_with_multi_names
FROM abhi_bi_platform_prod.ga.fwa_g_node_manager
GROUP BY role ORDER BY role;
```


```sql
%sql




-- %sql
-- FWA-G-C20 | edges: PolicyTerm -> lowest level (FLS) and child -> parent (REPORTS_TO)
-- sources : ga.fwa_g_term_hierarchy_v0
-- Parent = next filled level up within the sheet (skips blank levels, e.g. Agency RM 12% fill).
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy
USING DELTA AS
WITH h AS (
    SELECT term_id, issue_date, sheet, level_rank, role, code,
           LAG(role) OVER (PARTITION BY term_id ORDER BY level_rank) AS parent_role,
           LAG(code) OVER (PARTITION BY term_id ORDER BY level_rank) AS parent_code,
           MAX(level_rank) OVER (PARTITION BY term_id) AS lowest_rank
    FROM abhi_bi_platform_prod.ga.fwa_g_term_hierarchy_v0
),
policy_edge AS (
    SELECT term_id AS src, concat('SalesPerson:', role, ':', code) AS dst,
           concat('POLICY_', role) AS edge_type, issue_date AS event_date, sheet,
           1 AS n_terms, issue_date AS last_date
    FROM h WHERE level_rank = lowest_rank
),
reports AS (
    SELECT concat('SalesPerson:', role, ':', code) AS src,
           concat('SalesPerson:', parent_role, ':', parent_code) AS dst,
           'REPORTS_TO' AS edge_type, MIN(issue_date) AS event_date, MIN(sheet) AS sheet,
           COUNT(DISTINCT term_id) AS n_terms, MAX(issue_date) AS last_date
    FROM h WHERE parent_code IS NOT NULL
    GROUP BY 1, 2
)
SELECT * FROM policy_edge
UNION ALL
SELECT * FROM reports;
-- event_date = first issue date seen; last_date = last. Hierarchy = current mapping (B07), not issuance-stamped.
```


```sql
%sql


-- %sql
-- FWA-G-C20-CHK | counts + orphans + same child reporting to >1 parent
SELECT e.edge_type, COUNT(*) AS edges,
       COUNT_IF(m.id IS NULL) AS dst_orphans,
       COUNT(DISTINCT e.src) AS distinct_src
FROM abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_manager m ON e.dst = m.id
GROUP BY e.edge_type ORDER BY e.edge_type;
-- REPORTS_TO: edges > distinct_src => some children have >1 parent (report, keep all)
```


```sql
%sql


-- %sql
-- FWA-G-C21 | node table: branch (REPLACES C07) - branch_code + branch_name from NOC
-- sources : ga.policy_v0, ga.fwa_g_noc_names_v0
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_node_branch
USING DELTA AS
WITH b AS (
    SELECT NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '') AS branch_code, issue_date
    FROM abhi_bi_platform_prod.ga.policy_v0
    WHERE issued_in_pilot OR referenced_by_pilot_claim
),
nm AS (
    SELECT branch_code, branch_name FROM (
        SELECT branch_code, branch_name,
               ROW_NUMBER() OVER (PARTITION BY branch_code ORDER BY COUNT(*) DESC, branch_name) AS rn
        FROM abhi_bi_platform_prod.ga.fwa_g_noc_names_v0
        WHERE branch_code IS NOT NULL AND branch_name IS NOT NULL
        GROUP BY branch_code, branch_name
    ) WHERE rn = 1
)
SELECT concat('Branch:', b.branch_code) AS id, b.branch_code, nm.branch_name,
       MIN(b.issue_date) AS first_seen_date, COUNT(*) AS n_policy_terms
FROM b LEFT JOIN nm ON b.branch_code = nm.branch_code
WHERE b.branch_code IS NOT NULL
GROUP BY b.branch_code, nm.branch_name;
```


```sql
%sql




-- %sql
-- FWA-G-C21-CHK | expect 288 rows = ids ; name fill
SELECT COUNT(*) AS rows, COUNT(DISTINCT id) AS ids,
       ROUND(100 * COUNT(branch_name) / COUNT(*), 2) AS branch_name_fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_node_branch;
```


```sql
%sql


-- %sql
-- FWA-G-C22 | edge: PolicyTerm -> Branch
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_edge_policy_branch
USING DELTA AS
SELECT id AS src, concat('Branch:', NULLIF(UPPER(TRIM(CAST(branch_code AS STRING))), '')) AS dst,
       'POLICY_BRANCH' AS edge_type, issue_date AS event_date
FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
WHERE NULLIF(TRIM(CAST(branch_code AS STRING)), '') IS NOT NULL;
```


```sql
%sql


-- %sql
-- FWA-G-C22-CHK
SELECT COUNT(*) AS edges, COUNT_IF(b.id IS NULL) AS dst_orphans,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term) AS terms
FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_branch e
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_branch b ON e.dst = b.id;
```


```sql
%sql


-- %sql
-- FWA-G-C23 | side: member BMI versions (member level: policy_id + customer_code)
-- sources : silver.dim_customer_health, ga.member_v0, ga.fwa_g_node_policy_term
-- reuses  : user's bmi_data logic (fact_policy_membership is_member -> dim_customer_health on
--           customer_code + policy_id). member_v0 is already the is_member roster, so no 3rd join.
--           Kept ALL versions (not just meta_is_current) so timing can be checked, like C15.
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_bmi_versions
USING DELTA AS
WITH keys AS (
    SELECT DISTINCT m.member_code, t.policy_id
    FROM abhi_bi_platform_prod.ga.member_v0 m
    JOIN abhi_bi_platform_prod.ga.fwa_g_node_policy_term t ON m.policy_id = t.policy_id
)
SELECT k.member_code, k.policy_id,
       TRY_CAST(h.bmi AS DOUBLE) AS bmi,
       h.meta_load_ts AS updated_at,
       h.meta_is_current
FROM abhi_data_platform_prod.silver.dim_customer_health h
JOIN keys k
  ON TRY_CAST(h.policy_id AS BIGINT) = k.policy_id
 AND NULLIF(UPPER(TRIM(CAST(h.customer_code AS STRING))), '') = k.member_code
WHERE h.bmi IS NOT NULL;
```


```sql
%sql




-- %sql
-- FWA-G-C24 | member-term BMI (one row per member + policy_id)
--   bmi_current  = MAX over current rows (same as user's query, but per member, not per policy)
--   bmi_first    = value on earliest version (closest to issuance)
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_g_member_bmi
USING DELTA AS
SELECT member_code, policy_id,
       MAX(CASE WHEN meta_is_current THEN bmi END)       AS bmi_current,
       MIN_BY(bmi, updated_at)                           AS bmi_first,
       MIN(updated_at)                                   AS bmi_first_ts,
       COUNT(DISTINCT bmi)                               AS bmi_values,     -- audit
       COUNT(*)                                          AS bmi_versions    -- audit
FROM abhi_bi_platform_prod.ga.fwa_g_member_bmi_versions
GROUP BY member_code, policy_id;
```


```sql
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
```


### Phase D — notebook `phase_D_checks`


```sql
%sql
-- =====================================================================
-- fwa_g_build : PHASE D - checks T1..T5, T10, T11 (playbook v2.5 §4) + schema card (§6.1)
-- Window : 2022-01-01 .. 2026-09-01 (excl)
-- Every check returns a number + status (PASS / WARN / FAIL). Read-only except D08 (schema card).
-- Table name note: playbook "fwa_g_edge_reports_to" was built as fwa_g_edge_hierarchy (edge_type REPORTS_TO).
-- =====================================================================
```


```sql
%sql




-- %sql
-- FWA-G-D01 | T1: one row per id in every node table + row count of every fwa_g table
-- sources : all fwa_g_node_* / fwa_g_edge_* / side tables
-- window  : n/a
-- reuses  : FWA-G-C16 (extended with manager node, hierarchy + branch edges, BMI)
-- run     : <date time>
WITH t AS (
          SELECT 'node' AS kind, 'fwa_g_node_claim' AS tbl, COUNT(*) AS rows, COUNT(DISTINCT id) AS ids FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
UNION ALL SELECT 'node', 'fwa_g_node_policy_term', COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
UNION ALL SELECT 'node', 'fwa_g_node_member',      COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_member
UNION ALL SELECT 'node', 'fwa_g_node_hospital',    COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_hospital
UNION ALL SELECT 'node', 'fwa_g_node_salesperson', COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_salesperson
UNION ALL SELECT 'node', 'fwa_g_node_manager',     COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_manager
UNION ALL SELECT 'node', 'fwa_g_node_branch',      COUNT(*), COUNT(DISTINCT id) FROM abhi_bi_platform_prod.ga.fwa_g_node_branch
UNION ALL SELECT 'edge', 'fwa_g_edge_claim_member',    COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member
UNION ALL SELECT 'edge', 'fwa_g_edge_claim_policy',    COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy
UNION ALL SELECT 'edge', 'fwa_g_edge_claim_hospital',  COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital
UNION ALL SELECT 'edge', 'fwa_g_edge_member_policy',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_member_policy
UNION ALL SELECT 'edge', 'fwa_g_edge_policy_seller',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller
UNION ALL SELECT 'edge', 'fwa_g_edge_hierarchy',       COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy
UNION ALL SELECT 'edge', 'fwa_g_edge_policy_branch',   COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_branch
UNION ALL SELECT 'edge', 'fwa_g_edge_claim_same_stay', COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay
UNION ALL SELECT 'side', 'fwa_g_label',                  COUNT(*), COUNT(DISTINCT claim_no) FROM abhi_bi_platform_prod.ga.fwa_g_label
UNION ALL SELECT 'side', 'fwa_g_seller_exposure',        COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure
UNION ALL SELECT 'side', 'fwa_g_member_health_versions', COUNT(*), NULL FROM abhi_bi_platform_prod.ga.fwa_g_member_health_versions
UNION ALL SELECT 'side', 'fwa_g_member_bmi',             COUNT(*), COUNT(DISTINCT member_code, policy_id) FROM abhi_bi_platform_prod.ga.fwa_g_member_bmi
UNION ALL SELECT 'side', 'fwa_g_member_city_v0',         COUNT(*), COUNT(DISTINCT policy_id, member_code) FROM abhi_bi_platform_prod.ga.fwa_g_member_city_v0
)
SELECT kind, tbl, rows, ids,
       CASE WHEN ids IS NULL THEN 'INFO'
            WHEN rows = ids  THEN 'PASS' ELSE 'FAIL' END AS t1_status
FROM t ORDER BY kind, tbl;
```


```sql
%sql


-- %sql
-- FWA-G-D02 | T2: orphans - every edge src and dst exists in its node table
-- sources : all fwa_g_edge_* + node tables
-- window  : n/a
-- reuses  : C08..C22 -CHK cells (combined, both ends)
-- run     : <date time>
WITH e AS (
          SELECT 'claim_member' AS edge, src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member
UNION ALL SELECT 'claim_policy',   src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy
UNION ALL SELECT 'claim_hospital', src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital
UNION ALL SELECT 'member_policy',  src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_member_policy
UNION ALL SELECT 'policy_seller',  src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller
UNION ALL SELECT 'policy_branch',  src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_branch
UNION ALL SELECT 'claim_same_stay',src, dst FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_same_stay
UNION ALL SELECT CASE WHEN edge_type = 'REPORTS_TO' THEN 'reports_to' ELSE 'policy_manager' END, src, dst
          FROM abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy
),
n AS (   -- all node ids in one place
          SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_claim
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_policy_term
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_member
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_hospital
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_salesperson
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_manager
UNION ALL SELECT id FROM abhi_bi_platform_prod.ga.fwa_g_node_branch
)
SELECT e.edge, COUNT(*) AS edges,
       COUNT_IF(ns.id IS NULL) AS src_orphans,
       COUNT_IF(nd.id IS NULL) AS dst_orphans,
       CASE WHEN COUNT_IF(ns.id IS NULL) + COUNT_IF(nd.id IS NULL) = 0 THEN 'PASS' ELSE 'FAIL' END AS t2_status
FROM e
LEFT JOIN n ns ON e.src = ns.id
LEFT JOIN n nd ON e.dst = nd.id
GROUP BY e.edge ORDER BY e.edge;
-- Expected: claim_member dst_orphans = 174 (FAIL) -> fix with FWA-G-D02b below, then re-run D02.
```


```sql
%sql


-- %sql
-- FWA-G-D02b | FIX for T2: add claim members that are not on any resolved policy-term roster
-- sources : ga.fwa_g_node_member, ga.fwa_g_node_claim, ga.fwa_g_member_profile_v0, ga.fwa_g_member_city_v0
-- window  : n/a
-- reuses  : FWA-G-C04 columns; member_dob_status = 'NOT_ON_ROSTER' marks the added rows
-- run     : <date time>
INSERT INTO abhi_bi_platform_prod.ga.fwa_g_node_member (id, member_code, gender, member_dob_status, customer_city, customer_state, gender_values)
SELECT concat('Member:', c.member_code) AS id,
       c.member_code,
       MAX(g.gender), 'NOT_ON_ROSTER', MAX(ct.customer_city), MAX(ct.customer_state), MAX(g.gender_values)
FROM (SELECT DISTINCT member_code FROM abhi_bi_platform_prod.ga.fwa_g_node_claim WHERE member_code IS NOT NULL) c
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_member m ON m.member_code = c.member_code
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_member_profile_v0 g ON g.member_code = c.member_code
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_member_city_v0   ct ON ct.member_code = c.member_code
WHERE m.member_code IS NULL
GROUP BY c.member_code;
-- Column list must match fwa_g_node_member; if INSERT errors on columns, run DESCRIBE and align.
-- Expect ~174 rows inserted (fewer if claims share a member). Re-run D01 (T1) and D02 (T2).
```


```sql
%sql




-- %sql
-- FWA-G-D03 | T3a: claim node count = scoped claims ; labelled subset = 64,374
-- sources : ga.fwa_g_node_claim, ga.claim_v0, ga.fwa_g_label
-- window  : 2022-01-01 .. 2026-09-01
-- reuses  : FWA-G-C02-CHK
-- run     : <date time>
SELECT (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)              AS claim_nodes,
       (SELECT COUNT(DISTINCT claim_no) FROM abhi_bi_platform_prod.ga.claim_v0)      AS scoped_claims,
       (SELECT SUM(is_labelled) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)      AS labelled_on_nodes,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_label)                   AS label_rows,
       (SELECT MIN(intimation_date) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)  AS min_intimation,
       (SELECT MAX(intimation_date) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)  AS max_intimation,
       CASE WHEN (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim)
                 = (SELECT COUNT(DISTINCT claim_no) FROM abhi_bi_platform_prod.ga.claim_v0)
             AND (SELECT SUM(is_labelled) FROM abhi_bi_platform_prod.ga.fwa_g_node_claim) = 64374
            THEN 'PASS' ELSE 'FAIL' END AS t3_status;
```


```sql
%sql


-- %sql
-- FWA-G-D04 | T3b + §6.3: claims, labelled claims and positives per intimation month
-- sources : ga.fwa_g_node_claim, ga.fwa_g_label
-- run     : <date time>
SELECT DATE_TRUNC('MONTH', c.intimation_date) AS intimation_month,
       COUNT(*)                               AS claims,
       SUM(c.is_labelled)                     AS labelled,
       COUNT_IF(l.y = 1)                      AS positives,
       ROUND(100 * COUNT_IF(l.y = 1) / NULLIF(SUM(c.is_labelled), 0), 2) AS positive_pct,
       ROUND(100 * COUNT_IF(c.is_labelled = 1 AND c.dod IS NOT NULL) / NULLIF(SUM(c.is_labelled), 0), 2) AS labelled_with_dod_pct
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_label l ON c.claim_no = l.claim_no
GROUP BY 1 ORDER BY 1;
-- Read: no empty months inside the window; note the latest month with a reasonable number of labels.
```


```sql
%sql




-- %sql
-- FWA-G-D05 | T4: every claim has exactly 1 member, 1 policy term, 1 hospital edge
-- sources : ga.fwa_g_node_claim + claim edges
-- run     : <date time>
WITH cm AS (SELECT src, COUNT(*) AS n FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member   GROUP BY src),
     cp AS (SELECT src, COUNT(*) AS n FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy   GROUP BY src),
     ch AS (SELECT src, COUNT(*) AS n FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital GROUP BY src)
SELECT 'member' AS edge,
       COUNT_IF(cm.n IS NULL) AS claims_with_0, COUNT_IF(cm.n = 1) AS claims_with_1, COUNT_IF(cm.n > 1) AS claims_with_gt1
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c LEFT JOIN cm ON c.id = cm.src
UNION ALL
SELECT 'policy_term', COUNT_IF(cp.n IS NULL), COUNT_IF(cp.n = 1), COUNT_IF(cp.n > 1)
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c LEFT JOIN cp ON c.id = cp.src
UNION ALL
SELECT 'hospital', COUNT_IF(ch.n IS NULL), COUNT_IF(ch.n = 1), COUNT_IF(ch.n > 1)
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c LEFT JOIN ch ON c.id = ch.src;
-- Expected: member 0-edge = 3, policy 0-edge = 204, hospital 0-edge = 33, all >1 = 0.
-- Status: >1 anywhere = FAIL ; 0-edge only = WARN (report counts, labelled share in D05b).
```


```sql
%sql


-- %sql
-- FWA-G-D05b | T4 detail: are the 0-edge claims labelled? (by label)
SELECT l.y,
       COUNT_IF(c.member_code IS NULL)       AS no_member,
       COUNT_IF(c.matched_policy_id IS NULL) AS no_policy_term,
       COUNT_IF(c.hospital_code IS NULL)     AS no_hospital
FROM abhi_bi_platform_prod.ga.fwa_g_label l
JOIN abhi_bi_platform_prod.ga.fwa_g_node_claim c ON l.claim_no = c.claim_no
GROUP BY l.y ORDER BY l.y;
```


```sql
%sql


-- %sql
-- FWA-G-D06 | T5a: degree distributions (claims per hospital / member / policy term; policies per seller / FLS)
-- sources : edge tables
-- run     : <date time>
WITH d AS (
          SELECT 'claims_per_hospital' AS metric, dst AS node, COUNT(*) AS deg FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital GROUP BY dst
UNION ALL SELECT 'claims_per_member',      dst, COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_member   GROUP BY dst
UNION ALL SELECT 'claims_per_policy_term', dst, COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy   GROUP BY dst
UNION ALL SELECT 'policies_per_agent',     dst, COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller  GROUP BY dst
UNION ALL SELECT 'policies_per_fls',       dst, COUNT(*) FROM abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy
          WHERE edge_type = 'POLICY_FLS' GROUP BY dst
UNION ALL SELECT 'issued_terms_per_agent', seller_code, SUM(n_policy_terms_issued) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure GROUP BY seller_code
)
SELECT metric, COUNT(*) AS nodes,
       PERCENTILE_APPROX(deg, 0.5)  AS p50,
       PERCENTILE_APPROX(deg, 0.9)  AS p90,
       PERCENTILE_APPROX(deg, 0.99) AS p99,
       MAX(deg) AS max_deg
FROM d GROUP BY metric ORDER BY metric;
```


```sql
%sql




-- %sql
-- FWA-G-D07a | T5b: top 20 hospitals by scoped claims (code + name; hospital names are not personal data)
SELECT h.hospital_code, h.hospital_name, h.city, h.state, COUNT(*) AS claims,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM abhi_bi_platform_prod.ga.fwa_g_edge_claim_hospital e
JOIN abhi_bi_platform_prod.ga.fwa_g_node_hospital h ON e.dst = h.id
GROUP BY 1, 2, 3, 4 ORDER BY claims DESC LIMIT 20;
```


```sql
%sql
-- %sql
-- FWA-G-D07b | T5c: top 20 sellers by claim-linked policy terms (codes + channel only; seller names are personal - rule 6)
SELECT s.code AS agent_code, s.new_channel, s.sub_channel,
       COUNT(*) AS claim_linked_terms,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller e
JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.dst = s.id
GROUP BY 1, 2, 3 ORDER BY claim_linked_terms DESC LIMIT 20;
-- Read: codes like 0 / NA / DIRECT / house codes in the top 20 = dummy sellers (P-7) -> list in ASK.
```


```sql
%sql




-- %sql
-- FWA-G-D07c | T10: label integrity + positive share by source x intimation year
SELECT 'integrity' AS part, NULL AS selected_label_source, NULL AS intimation_year,
       COUNT(*) AS labelled, COUNT_IF(l.y = 1) AS positives,
       COUNT_IF(l.y NOT IN (0, 1) OR l.y IS NULL) AS bad_y,
       COUNT_IF(c.claim_no IS NULL) AS label_not_in_claim_nodes,
       CASE WHEN COUNT(*) = 64374 AND COUNT_IF(l.y NOT IN (0, 1) OR l.y IS NULL) = 0
             AND COUNT_IF(c.claim_no IS NULL) = 0 THEN 'PASS' ELSE 'FAIL' END AS t10_status
FROM abhi_bi_platform_prod.ga.fwa_g_label l
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_claim c ON l.claim_no = c.claim_no
UNION ALL
SELECT 'by_source_year', l.selected_label_source, CAST(YEAR(c.intimation_date) AS STRING),
       COUNT(*), COUNT_IF(l.y = 1), NULL, NULL,
       CAST(ROUND(100 * COUNT_IF(l.y = 1) / COUNT(*), 2) AS STRING)   -- positive_pct in status column
FROM abhi_bi_platform_prod.ga.fwa_g_label l
JOIN abhi_bi_platform_prod.ga.fwa_g_node_claim c ON l.claim_no = c.claim_no
GROUP BY l.selected_label_source, YEAR(c.intimation_date)
ORDER BY part, selected_label_source, intimation_year;
```


```sql
%sql




-- %sql
-- FWA-G-D07d | T11: seller exposure = issuance rows from 2022 ; every seller in salesperson nodes
SELECT (SELECT SUM(n_policy_terms_issued) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure)                      AS exposure_terms,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot)                               AS issuance_rows_from_2022,
       (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot AND agent_code IS NULL)        AS rows_without_agent,
       (SELECT COUNT(DISTINCT e.seller_code) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure e
          LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.seller_code = s.code
         WHERE s.code IS NULL)                                                                                       AS sellers_missing_in_nodes,
       CASE WHEN (SELECT COUNT(DISTINCT e.seller_code) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure e
                    LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_node_salesperson s ON e.seller_code = s.code
                   WHERE s.code IS NULL) > 0 THEN 'FAIL'
            WHEN (SELECT SUM(n_policy_terms_issued) FROM abhi_bi_platform_prod.ga.fwa_g_seller_exposure)
               = (SELECT COUNT(*) FROM abhi_bi_platform_prod.ga.policy_v0 WHERE issued_in_pilot) THEN 'PASS'
            ELSE 'WARN' END AS t11_status;
-- Expected: 4,165,186 vs 4,165,195 -> WARN (gap = 9 rows with no agent_code; excluded by design).
```


```sql
%sql




-- %sql
-- FWA-G-D07e | §6.2 join-path test: claim -> policy term -> agent -> (FLS -> reports_to), row counts only
SELECT COUNT(*)                         AS claims,
       COUNT(cp.dst)                    AS with_policy_term,
       COUNT(ps.dst)                    AS with_agent,
       COUNT(pf.dst)                    AS with_lowest_manager_level,
       COUNT(rt.dst)                    AS with_reports_to_parent
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_edge_claim_policy cp ON c.id = cp.src
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_edge_policy_seller ps ON cp.dst = ps.src
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy pf ON cp.dst = pf.src AND pf.edge_type LIKE 'POLICY_%'
LEFT JOIN abhi_bi_platform_prod.ga.fwa_g_edge_hierarchy rt ON pf.dst = rt.src AND rt.edge_type = 'REPORTS_TO';
-- claims > 432,140 => some lowest-level node has >1 parent (6 known); report the difference.
```


```python
# -- =====================================================================
# -- FWA-G-D08 | schema card ga.fwa_g_schema_card (§6.1) - PYTHON cell (dynamic over all fwa_g_* columns)
# -- Paste the block below into a %python cell.
# -- =====================================================================


# FWA-G-D08 | schema card: one row per column of every fwa_g_* table
# sources : all abhi_bi_platform_prod.ga.fwa_g_* tables
# reuses  : new
# run     : <date time>
from pyspark.sql import functions as F, types as T
import json


CAT = "abhi_bi_platform_prod.ga"
tables = [r.tableName for r in spark.sql(f"SHOW TABLES IN {CAT} LIKE 'fwa_g_*'").collect()
          if r.tableName != "fwa_g_schema_card"]


# never profile values of these (rule 6): ids, codes of people, names, DOB, address
NO_TOP = ("id", "src", "dst", "claim_no", "source_claim_id", "member_code", "policy_number", "policy_id",
          "agent_code", "advisor_code", "current_rm_code", "code", "seller_code", "name", "hospital_name",
          "branch_name", "zonal_manager", "regional_manager", "area_manager", "branch_manager",
          "current_rm_name", "agent_name", "diagnosis", "birth_date", "patient_dob")
AMOUNT_HINT = ("amount", "amt", "premium", "sum_insured")


# available_at tags (rule 9); anything not listed = ASK
TAG = {
  "intimation": ["intimation_date","doa","expected_doa","expected_dod","claim_category","treatment_type",
                 "network_status_raw","icd_level1","icd_level2","icd_block","icd_category","diagnosis",
                 "estimate_amount_raw","claim_sum_insured_raw","hospital_code","rohini_claimtab_raw",
                 "admission_type","benefit_name","dm_claim_category","hospital_caution_status","rohini_id",
                 "hospital_pin_code","insured_city","insured_state","room_catgeory_opted",
                 "expected_date_of_admission","pcs_code","pcs_description","patient_age_recorded",
                 "age_at_intimation_from_dob","age_candidate","age_source"],
  "final_bill": ["dod","date_of_discharge","claim_amount_raw","total_claimed_amount","claimed_amount_nonpositive"],
  "outcome":    ["y"],
  "issuance":   ["term_start","term_end","issue_date","product_code","product_name","product_category","plan_code",
                 "plan_name","policy_variant","business_type","sum_insured","gross_premium","net_premium",
                 "number_of_members","policy_term","policy_num_renewal_years","family_type","pricing_zone",
                 "stp_nstp","uw_stp_nstp_n","new_channel","sub_channel","gender","dm_gender","dm_relationship",
                 "relationship_with_proposer","is_proposer","is_payer","customer_city","customer_state",
                 "individual_family_floater","intermediary_category","bmi_first","policy_city","policy_state"],
  "key":        ["id","src","dst","claim_no","source_claim_id","member_code","policy_number","policy_id",
                 "matched_policy_id","matched_term_start","matched_term_end","claim_term_start","claim_term_end",
                 "agent_code","advisor_code","branch_code","zonal_manager_code","regional_manager_code",
                 "area_manager_code","bm_code","current_rm_code","code","seller_code","event_date","edge_type"],
  "audit":      ["claim_agent_code","term_match_status","claim_source_rows_in_scope","dm_matched",
                 "end_date_variants_for_same_start","distinct_member_cities","gender_values","rohini_values",
                 "channel_values","name_values","city_values","addr_rows","bmi_values","bmi_versions",
                 "selected_label_source","label_resolution_status","valid_sources_disagree","is_labelled",
                 "member_dob_status","age_disagreement_gt_1","updated_at","meta_is_current","bmi_first_ts",
                 "source_table","n_claims","n_policy_terms","first_seen_date","last_seen_date","first_claim_date"],
}
TAG_OF = {c: t for t, cols in TAG.items() for c in cols}
# label table: y is the target; health side tables: values usable only for versions before term start
SPECIAL = {("fwa_g_member_health_versions","pre_existing_disease"): "issuance (versions before term start only)",
           ("fwa_g_member_health_versions","chronic_disease_type"): "issuance (versions before term start only)",
           ("fwa_g_member_bmi","bmi_current"): "audit (current value; use bmi_first)"}


rows = []
for t in tables:
    df = spark.table(f"{CAT}.{t}")
    n = df.count()
    for f in df.schema.fields:
        c, dt = f.name, f.dataType
        col = F.col(f"`{c}`")
        is_num  = isinstance(dt, (T.IntegerType, T.LongType, T.DoubleType, T.FloatType, T.DecimalType, T.ShortType))
        is_date = isinstance(dt, (T.DateType, T.TimestampType))
        filled = col.isNotNull() & (F.trim(col.cast("string")) != "")
        aggs = [F.sum(F.when(filled, 1).otherwise(0)).alias("filled"),
                F.approx_count_distinct(col).alias("n_distinct")]
        if is_num or is_date:
            aggs += [F.min(col).cast("string").alias("mn"), F.max(col).cast("string").alias("mx")]
        if is_num:
            aggs += [F.expr(f"percentile_approx(`{c}`, array(0.01, 0.5, 0.99))").alias("pct")]
            if any(h in c.lower() for h in AMOUNT_HINT):
                aggs += [F.sum(F.when(col <= 0, 1).otherwise(0)).alias("nonpos")]
        r = df.agg(*aggs).collect()[0].asDict()
        top = None
        if r["n_distinct"] is not None and r["n_distinct"] <= 50 and c not in NO_TOP and not is_num and not is_date:
            top = json.dumps({str(x[c]): x["count"] for x in df.groupBy(col.alias(c)).count().orderBy(F.desc("count")).collect()})
        pct = r.get("pct") or [None, None, None]
        rows.append((t, c, dt.simpleString(),
                     SPECIAL.get((t, c), TAG_OF.get(c, "ASK")),
                     round(100.0 * r["filled"] / n, 2) if n else None,
                     int(r["n_distinct"]) if r["n_distinct"] is not None else None,
                     r.get("mn"), r.get("mx"),
                     None if pct[0] is None else float(pct[0]),
                     None if pct[1] is None else float(pct[1]),
                     None if pct[2] is None else float(pct[2]),
                     top,
                     round(100.0 * r["nonpos"] / n, 2) if "nonpos" in r and n else None,
                     f"{CAT}.{t}", None))


schema = ("table_name string, column_name string, data_type string, available_at string, fill_pct double, "
          "n_distinct long, min_value string, max_value string, p01 double, p50 double, p99 double, "
          "top_values string, zero_or_negative_pct double, source string, notes string")
spark.createDataFrame(rows, schema).write.mode("overwrite").format("delta") \
     .saveAsTable(f"{CAT}.fwa_g_schema_card")
print(len(tables), "tables,", len(rows), "columns profiled")
```


```sql
%sql




-- %sql
-- FWA-G-D08-CHK | schema card: one row per (table, column); columns still tagged ASK
SELECT COUNT(*) AS rows, COUNT(DISTINCT table_name, column_name) AS keys,
       COUNT(DISTINCT table_name) AS tables,
       COUNT_IF(available_at = 'ASK') AS columns_tagged_ask
FROM abhi_bi_platform_prod.ga.fwa_g_schema_card;
```


```sql
%sql




-- %sql
-- FWA-G-D08b | list the ASK-tagged columns (to tag by hand or put on the ASK list)
SELECT table_name, column_name, data_type, fill_pct
FROM abhi_bi_platform_prod.ga.fwa_g_schema_card
WHERE available_at = 'ASK'
ORDER BY table_name, column_name;
```


Cells run separately before Phase D (results pasted in chat, not in an exported notebook):


```sql
-- FWA-G-D00a | PED: does the value change across versions? (by label)
WITH v AS (
  SELECT member_code, policy_id,
         COUNT(DISTINCT pre_existing_disease) AS ped_values,
         MAX(CASE WHEN meta_is_current THEN pre_existing_disease END) AS ped_current,
         MIN_BY(pre_existing_disease, updated_at) AS ped_first
  FROM abhi_bi_platform_prod.ga.fwa_g_member_health_versions
  GROUP BY 1, 2)
SELECT l.y, COUNT(*) AS claims,
       COUNT_IF(v.ped_values > 1) AS ped_changed,
       COUNT_IF(v.ped_first IS NULL AND v.ped_current IS NOT NULL) AS ped_added_later
FROM abhi_bi_platform_prod.ga.fwa_g_label l
JOIN abhi_bi_platform_prod.ga.fwa_g_node_claim c ON l.claim_no = c.claim_no
LEFT JOIN v ON c.matched_policy_id = v.policy_id AND c.member_code = v.member_code
GROUP BY l.y ORDER BY l.y;
-- result: y=0 36,510 / 375 / 560 ; y=1 27,864 / 748 / 857
```


```sql
-- FWA-G-D00b | BMI out-of-range by age band
SELECT CASE WHEN c.age_candidate < 18 THEN '<18' ELSE '18+' END AS age_band,
       COUNT(*) AS claims,
       COUNT_IF(b.bmi_first < 10 OR b.bmi_first > 70) AS bmi_out_of_range
FROM abhi_bi_platform_prod.ga.fwa_g_node_claim c
JOIN abhi_bi_platform_prod.ga.fwa_g_member_bmi b
  ON c.matched_policy_id = b.policy_id AND c.member_code = b.member_code
WHERE c.is_labelled = 1
GROUP BY 1;
-- result: <18 6,254 / 355 ; 18+ 58,107 / 2,569
```