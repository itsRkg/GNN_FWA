# 08 · Data pull playbook: feature discovery → SQL → data checks

**For:** the AI assistant on the office laptop (Databricks workspace).
**From:** Risheek, project GNN_FWA. Version 0.1, 3 Dec 2026. **The feature list here is a wish list, not final.**
**Your job:** find where each wanted feature lives, write optimised Spark SQL that pulls it into a few clean tables, run the data checks, and report back. You do **not** build features, models or graphs.

---

## 0. Rules (read first, follow always)

1. **Never invent.** No table, column, code value, business meaning or number may be guessed and written as fact. If you cannot find something, write `NOT FOUND` and move on.
2. **Every finding gets a status:** `FOUND` (seen with `DESCRIBE` + sample query) · `PARTIAL` (exists, but low fill or unclear meaning) · `NOT FOUND` · `ASK` (needs Risheek or the data owner).
3. **Meaning comes from data, not from the column name.** Before mapping a column, look at its distinct values / ranges on a sample. If the meaning is still unclear → `ASK`.
4. **Read-only.** Only `SELECT`, `DESCRIBE`, `SHOW`. Write only to the scratch schema `{{SCRATCH_SCHEMA}}` (ask Risheek for it). Never modify source tables.
5. **Data stays in the workspace** (IRDAI). Reports contain counts, percentages and column names only, no row-level customer data.
6. **Stop points:** stop and show Risheek your results (a) after discovery, (b) after the 1-month sample pull + checks. Do the full pull only after his OK.
7. **Placeholders** in this file look like `{{NAME}}`. Ask for any value you do not have; do not fill it yourself.
8. Keep it simple. Pull raw columns. **No derived features** (rates, lags, scores) in this step, except the key clean-ups listed in §4.

---

## 1. Why we need this data (context in five lines)

- Goal: a **claim-level fraud/waste/abuse (FWA) classifier that gives reasons** per flagged claim, and must beat the current claims model.
- Every claim is linked to its **policy, member, hospital, diagnosis (ICD), parent claim**, and through the policy to the **sourcing agent and sales hierarchy** (ZM → RM → AM → BM → … → agent). These links form a graph, so **keys and join coverage matter as much as the features**.
- Each column is tagged by **when it is known**: `issuance` (policy sold), `intimation` (claim reported), `outcome` (after the claim decision). Outcome columns are pulled but are **never** model inputs.
- A **fraud label per claim** (and the date it became known) is required. Finding it is top priority.
- The output of your work feeds the next session: column map, graph schema v0.2, data-quality report.

---

## 2. Target tables (what you build)

| Output table | Grain (one row per) | Primary key | Links |
|---|---|---|---|
| `fwa_raw_policy` | policy (incl. sourcing + hierarchy columns) | `policy_number` *(check: see §5 P-2)* | — |
| `fwa_raw_member` | member on a policy | (`member_id`, `policy_number`) | `policy_number` → policy |
| `fwa_raw_claim` | claim, **including child / extension claims** | `claim_id` | → policy, → member, → hospital, `parent_claim_id` → claim |
| `fwa_raw_claim_label` | labelled claim | `claim_id` | → claim |
| `fwa_raw_child_claim` *(only if such a source exists)* | child claim | `child_claim_id` | → parent `claim_id` |
| `fwa_raw_hospital` *(only if a hospital master exists)* | hospital | ROHINI code or hospital id | ← claim |
| `fwa_raw_hierarchy` *(only if an agency hierarchy master exists)* | sales person | employee / agent code | ← policy |

```
policy 1 ──< member          claim >── 1 policy
                              claim >── 1 member
                              claim >── 1 hospital
                              claim >── 0..1 parent claim
                              claim ──  0..1 label
```

**Population window:** claims intimated between `{{START_DATE}}` and `{{END_DATE}}`. Policy and member tables = policies issued in the window **plus** every policy referenced by those claims (older policies included), so no claim loses its policy.

---

## 3. Feature wish list

Priority: **P1** must have (key, label or core signal) · **P2** should have · **P3** only if easily available.
Tag: `key` · `issuance` · `intimation` · `outcome` (never a model input) · `filter` (pulled for filtering/grouping, not for the model).
"Names seen before" are column names from earlier screenshots: **hints to verify, not facts.**

### 3.1 Policy (incl. sourcing and hierarchy) → `fwa_raw_policy`

| Feature | P | Tag | Names seen before | Why / note |
|---|---|---|---|---|
| Policy number | P1 | key | `policy number` | Check whether renewals keep the same number (§5 P-2) |
| Issue date | P1 | issuance | `policy_issue_date`, `noc_policy_issue_date` | Anchor for early-claim logic. If both exist, pull both and report mismatches |
| Policy start / end date or tenure | P2 | issuance | — | Is the claim inside the policy period? Tenure 1/2/3 yr |
| Waiting period(s) | P2 | issuance | — | Initial / PED / specific-disease waiting; claims just after waiting ends are a known pattern. Pull if present |
| Premium (GEP) | P1 | issuance | `premium` | **ASK** whether GEP = gross earned or written premium. If both exist, pull both and say which is which. Earned premium changes over time → note its as-of date |
| Sum insured (SI) | P1 | issuance | `si_bucket` | Pull the amount if it exists, plus the bucket |
| Business type (fresh / renewal / port) | P1 | issuance | `business_type` | Early claims mean different things per type |
| Rollover / port details, first-inception (continuity) date | P2 | issuance | — | For renewals/ports, `issue_date` is not when the customer joined (open question Q14) |
| Product, plan, variant | P1 | issuance | `product_name`, `plan_name`, `policy_variant` | Product id is needed later for rule-based coverage checks |
| STP / NSTP flag | P2 | issuance | — | **ASK** meaning (assumed: issued without / with manual underwriting). Report distinct values |
| City and state (customer and/or sourcing) | P1 | issuance | `city_name`, `state_name`, `zone` | Find whether customer city and sourcing city are separate columns; pull both and label which is which |
| Zone | P2 | issuance | `zone` | |
| Channel | P1 | filter | `new_channel` | **Not for the model** (Risheek). Needed as hierarchy root and filter |
| Sub-channel | P1 | issuance | `sub_channel` | |
| Business category | P3 | filter | `business_category` | Overlaps with channel |
| Branch code + name | P1 | issuance | `branch_code`, `branch_name` | |
| Hierarchy for this policy: ZM, RM, AM, BM, SM/RM, supervisor | P1 | issuance | `zonal_manager`, `regional_manager`, `area_manager`, `area_manager_code`, `branch_manager`, `current_rm_name`, `current_rm_code`, `current_supervisor_name`, `current_supervisor_code` | **Codes beat names** (two people can share a name). Search for codes of every level. Check whether values are the mapping **at issuance** or **current** (`current_` prefix suggests current) |
| Sourcing agent | P1 | issuance | `agent_code`, `agent_name`, `advisor_code`, `fls_name` | Report overlap of `agent_code` vs `advisor_code`. Hints: `agent_code` came from a `bp.` source; `fls_name` from a `vw_noc_…` view (the screenshot was cut off; the NOC copy was commented out) |
| Who actually sold (if a manager sold directly) | P2 | issuance | — | Which column holds the seller in that case? → **ASK** if unclear |
| Agency partner | P3 | issuance | `agency_partner_code`, `agency_partner_name` | |
| Existing policy-level indicators | P3 | issuance | `total_members`, `max_age`, PA rider, auto-debit indicator, number of PED members | Already used in the demo; pull if cheap |
| Balance SI | — | — | — | Risheek listed it here, but it changes after every claim → belongs to the claim table as-of intimation (§3.3) |
| Coverage rules (covered / not covered diseases, co-pay, non-payables) | P3 | issuance | — | **Marked "too ambitious"** for now. Only report *whether* such a table exists and whether a co-pay % column is on the policy |

### 3.2 Member → `fwa_raw_member`

| Feature | P | Tag | Names seen before | Why / note |
|---|---|---|---|---|
| Member id | P1 | key | `member id` | Check if the same person keeps the same id across renewals/policies |
| Policy number | P1 | key | — | Foreign key to policy |
| Age (or DOB → age at issue) | P1 | issuance | — | If only DOB exists, pull DOB; age is computed later |
| Gender | P2 | issuance | — | |
| Relationship to proposer (self / spouse / child …) | P2 | issuance | — | |
| BMI (or height + weight) | P2 | issuance | — | Report ranges; do not clean |
| PED flag | P1 | issuance | `ped_flag` (assumed name), "Number of PED members" (policy level) | Real member-level PED column name is unknown |
| PED disease names / codes | P2 | issuance | — | If present |
| Chronic condition indicators | P1 | issuance | Chronic / Diabetes / Hypertension / Hyperlipidemia indicator | Member-level in the demo. Report the coding (0/1, Y/N …) |
| Chronic condition codes (ICD or text) | P2 | issuance | — | Only report what exists. **Which ICD codes count as "chronic" is Risheek's decision later; do not define it** |
| Smoker flag | P3 | issuance | — | If present |
| First inception / continuity date | P2 | issuance | — | Same as Q14 |

**Leakage check (important):** health fields (PED, chronic, BMI) may be **overwritten after a claim** reveals a disease. Look for an update timestamp, a history/audit table, or a proposal-form snapshot. Report what you find; prefer values as at issuance.

### 3.3 Claim → `fwa_raw_claim` (+ label, child claims)

| Feature | P | Tag | Names seen before | Why / note |
|---|---|---|---|---|
| Claim id | P1 | key | `claim id` | Demo format: parent `C1009882`, child `1009882/3` (verify on real data) |
| **Policy number on the claim** | P1 | key | — | Not in any list so far (open question Q13). If absent → `ASK`; do not invent a join rule |
| **Member id on the claim** | P1 | key | — | Same (Q13) |
| Parent / child link | P1 | key | — | Preferred: a separate child-claim table or parent-id column (more reliable). Fallback: derive from the id format (§4). Report which one you used |
| HS category | P2 | intimation | `HS Category` | **ASK** meaning. Report distinct values |
| Claim type (cashless / reimbursement) | P2 | intimation | — | If present |
| ICD chapter, block, level 1, level 2 (+ descriptions) | P1 | intimation | `icd chapter`, `icd block`, `icd level1`, `icd level2` | Report the code format (dots, length, mixed text) |
| Procedure description | P2 | intimation | `procedure description` | |
| Hospital: ROHINI code, hospital id/code, name, city, state, pincode | P1 | intimation | `rohinicode`, `hospital code` (low fill), `hospital name`, `hospital city`, `hospital state`, `hospital_pincode` | Foreign key to a hospital master if one exists. `rohinicode`, `hospital_pincode` were string-typed |
| Treating doctor (name / registration no.) | P3 | intimation | — | If available |
| Claim intimation date | P1 | intimation | `claim intimation date` | |
| DOA, DOD | P1 | intimation | `doa`, `dod` | DOD may not be known at intimation if the claim was intimated before admission |
| Claimed amount | P1 | intimation | `claimed amount` | |
| Balance SI at intimation | P3 | intimation | — | Only if stored **as at intimation**; a "current balance" field leaks the future → report, don't pull |
| Patient age | P2 | intimation | `patient_age` (string) | |
| TPA name | P2 | intimation | `tpa name` | |
| Payout bank name | P3 | intimation | `bank name` | |
| Incurred amount | P1 | outcome | `incurred_amount` | Loss ratio only; never a model input |
| Repudiation, denial, last action, final closure dates; claim status | P1 | outcome | `repudiation_date`, `denial_date`, `lastaction_date`, `finalclosuredate_date` | |
| Product on the claim (detail) | P2 | intimation | — | Coverage checks will be **rule-based, first layer only** (Risheek). Just make sure the claim carries a product/plan id |

**Fraud label → `fwa_raw_claim_label` (P1, highest priority):** find where it lives (SIU / investigation / fraud-repudiation / recovery tables). Pull: `claim_id`, label value as stored, label source table, **date the label became known** (investigation closure / decision date), and whether the claim was investigated at all. Report label values and counts as they are; do not map them to fraud / not-fraud yourself.

---

## 4. Phase A — Discovery (before writing any pull SQL)

**A1. Look at what already exists in the workspace first.** The current claims model and other analytics work probably already join these tables. Find its notebooks, feature tables, views and jobs (search the workspace for words like `fraud`, `fwa`, `siu`, `claim_model`, `noc`). Reuse their **joins and keys** where they are correct; note the source of each reuse.

**A2. Search column names across the catalog** (Unity Catalog). Adjust the keyword list, run per catalog if slow:

```sql
SELECT table_catalog, table_schema, table_name, column_name, data_type
FROM system.information_schema.columns
WHERE table_catalog = '{{CATALOG}}'
  AND lower(column_name) RLIKE 'policy|member|claim|parent|child|icd|rohini|hospital|pincode|doctor|agent|advisor|fls|zonal|regional|area_manager|branch|supervisor|rm_|hierarch|fraud|siu|investig|label|bmi|smok|ped|chronic|diabet|hypert|waiting|premium|gep|gwp|stp|balance|copay|tenure|inception|hs_cat'
ORDER BY table_schema, table_name, column_name;
```
If `system.information_schema` is not accessible, use `SHOW TABLES IN {{SCHEMA}}` and `DESCRIBE TABLE`.

**A3. Profile each candidate column on a small sample** (latest month, `LIMIT` or `TABLESAMPLE`): fill %, distinct count, top 10 values, min/max. Decide `FOUND` / `PARTIAL` / `ASK` from this, not from the name.

**A4. Write the discovery sheet** (deliverable 1):

| Feature (§3 name) | Status | Source table.column | Type | Fill % (sample) | Tag | Grain of source | Notes |
|---|---|---|---|---|---|---|---|

Add a second list **"Extra candidates found"**: useful-looking columns not in §3 (e.g. a pre-auth amount, room category, hospital tier). One line each: where, fill %, why it might help FWA. **Do not add them to the pull**; Risheek decides.

**A5. Stop point 1:** show the discovery sheet, the extra candidates and the open questions (§7). Wait for OK.

---

## 5. Phase B — Pull SQL (rules for correct and fast queries)

**Correctness**
- **B1. Grain first.** Before joining, prove each source's grain: `COUNT(*)` vs `COUNT(DISTINCT key)`. If a source has several rows per key (versions, endorsements, renewals), show examples and **ASK** which row to keep (e.g. the record as at issue date / intimation date). Do not silently pick one.
- **B2. Normalise keys the same way on both sides:** `upper(trim(cast(x AS STRING)))`. No other cleaning.
- **B3. Fan-out check after every join:** row count must equal the left table's row count. If it grows, the right side is not unique on the key → fix with B1, don't `DISTINCT` it away.
- **B4. Use `LEFT JOIN` from the grain table** so missing links stay visible as NULLs (they feed the coverage checks).
- **B5. Child claims:** use a parent-id column or child table if found. Only if neither exists, derive: strip spaces, upper-case; `^C?(\d+)$` = parent `C<digits>`; `^C?(\d+)/(\d+)$` = child of `C<digits>` with extension number. Keep the raw id too. Report how many ids match neither pattern.
- **B6. Policy P-2:** if `policy_number` repeats across policy years, the policy grain is (`policy_number`, policy start/issue date). Report this; the claim then links to the policy year whose period contains `doa`. **ASK** before implementing.

**Performance**
- **B7. Filter early** on date columns (ideally partition columns) inside each source CTE; select only the needed columns, never `SELECT *`.
- **B8. One CTE per source**, then joins, then the final `SELECT` with target names from §3 (snake_case).
- **B9. Broadcast small dimension tables** (hospital master, hierarchy master, ICD master): `/*+ BROADCAST(h) */`.
- **B10. Write results as Delta:** `CREATE OR REPLACE TABLE {{SCRATCH_SCHEMA}}.fwa_raw_<name> AS …`. Do not `collect()` / `toPandas()` full tables.
- **B11. Sample first:** run every query on one month (`{{SAMPLE_MONTH}}`), run §6 checks, stop point 2, then the full window.

**Skeleton (shape only; every `{{…}}` comes from your discovery sheet):**

```sql
-- file: 03_claim.sql | sources: <list> | window: {{START_DATE}}..{{END_DATE}} | run: <date>
CREATE OR REPLACE TABLE {{SCRATCH_SCHEMA}}.fwa_raw_claim AS
WITH c AS (
  SELECT upper(trim(cast({{claim_id_col}} AS STRING)))      AS claim_id_raw,
         upper(trim(cast({{policy_col}} AS STRING)))        AS policy_number,
         upper(trim(cast({{member_col}} AS STRING)))        AS member_id,
         {{intimation_date_col}} AS claim_intimation_date, {{doa_col}} AS doa, {{dod_col}} AS dod,
         {{claimed_amount_col}}  AS claimed_amount
         -- … other §3.3 columns, same pattern
  FROM {{claim_source}}
  WHERE {{intimation_date_col}} BETWEEN '{{START_DATE}}' AND '{{END_DATE}}'
),
h AS (SELECT … FROM {{hospital_master}})          -- only if a master exists
SELECT /*+ BROADCAST(h) */ c.*, h.…
FROM c LEFT JOIN h ON c.{{hosp_key}} = h.{{hosp_key}};
```

Save each pull as its own file: `01_policy.sql`, `02_member.sql`, `03_claim.sql`, `04_label.sql` (+ `05_child_claim.sql`, `06_hospital.sql`, `07_hierarchy.sql` if used).

---

## 6. Phase C — Data checks after every pull

Report each check as a number + `PASS` / `WARN` / `FAIL`. Suggested thresholds are starting points; when unsure, just report the number.

| # | Table | Check | Report | Suggested flag |
|---|---|---|---|---|
| C1 | all | Row count; date range of main date | numbers | — |
| C2 | all | Primary-key uniqueness | duplicate count + 3 example keys | any duplicate = FAIL |
| C3 | all | Fill % per column | table | P1 column < 90% = WARN |
| C4 | all | Categoricals: distinct count + top 10 values (channel, business type, product, STP, HS category, label …) | table | unexpected codes = ASK |
| C5 | all | String-typed numbers (`patient_age`, age, BMI, pincode): share not castable to number; pincode not 6 digits | % | > 1% = WARN |
| C6 | policy | SI ≤ 0, premium ≤ 0, issue date in future | counts | any = WARN |
| C7 | policy | Hierarchy fill per level **by channel**; manager names linked to > 1 boss; `agent_code` vs `advisor_code` overlap; `noc_policy_issue_date` ≠ `policy_issue_date` | % / counts | report |
| C8 | member | Members per policy vs `total_members`; age outside 0–100; BMI outside 10–70; member ids on > 1 policy; health flags not in their expected code set | counts | report |
| C9 | claim | Date order: `issue_date ≤ doa ≤ dod`; doa outside policy period | % violating | > 2% = WARN |
| C10 | claim | **Intimation lag** = intimation − doa: % negative (intimated before admission), % zero, % positive; median | % | report (no threshold) |
| C11 | claim | Amounts: claimed < 0, incurred > claimed, incurred NULL on closed claims | counts | report |
| C12 | claim | ICD format: pattern counts for level 2 / level 1 (length, dots, letters); level 1 = first 3 chars of level 2? | % | report |
| C13 | claim | **Join coverage:** % claims finding their policy; their member; member actually on that policy; their hospital (by ROHINI / code / none) | % | < 95% = WARN |
| C14 | claim | Child claims: % of children whose parent exists; parent and child with same member & policy; ids matching no pattern | % | report |
| C15 | label | Label coverage **per intimation month**; label value counts; % with label date; label date before intimation date | table | label date < intimation = FAIL |

Two templates (adapt names):

```sql
-- C2 key uniqueness
SELECT COUNT(*) AS n_rows, COUNT(DISTINCT claim_id) AS n_keys FROM {{SCRATCH_SCHEMA}}.fwa_raw_claim;

-- C10 + C13 in one pass
SELECT
  AVG(CASE WHEN datediff(c.claim_intimation_date, c.doa) < 0 THEN 1.0 ELSE 0 END) AS share_lag_negative,
  AVG(CASE WHEN p.policy_number IS NOT NULL THEN 1.0 ELSE 0 END)                  AS cov_policy,
  AVG(CASE WHEN m.member_id     IS NOT NULL THEN 1.0 ELSE 0 END)                  AS cov_member_on_policy
FROM {{SCRATCH_SCHEMA}}.fwa_raw_claim c
LEFT JOIN {{SCRATCH_SCHEMA}}.fwa_raw_policy p ON c.policy_number = p.policy_number
LEFT JOIN {{SCRATCH_SCHEMA}}.fwa_raw_member m ON c.member_id = m.member_id AND c.policy_number = m.policy_number;
```

---

## 7. Open questions to answer during discovery (report each as answered / ASK)

1. Where is the **fraud label**, what values does it take, and is there a **label / decision date**? Are only investigated claims labelled?
2. Are **policy number** and **member id** on the claim table? Is there a **parent claim id** or child-claim table?
3. Does `policy_number` stay the same across renewals? Is there a **first inception / continuity** date?
4. Are hierarchy columns the mapping **at issuance** or **current**? Do codes exist for every level? Is there an **agency hierarchy master** table?
5. Meaning of **GEP**, **STP/NSTP**, **HS category** in the data.
6. Are member health fields (PED, chronic, BMI) **overwritten after claims**? Any history/audit table?
7. Is there a **hospital master** keyed by ROHINI / hospital id?
8. Is **Balance SI** stored as at intimation, or only as current?

---

## 8. What to hand back

1. **Discovery sheet** + extra candidates (§4 A4).
2. **SQL files** `01_…`–`07_…`, each with a header: sources, window, run date, key normalisation used.
3. **DQ report** (markdown): §6 table filled with numbers, PASS/WARN/FAIL, and a short list of the 5 biggest problems.
4. **Answers to §7**, with the evidence (table/column + sample counts) or `ASK`.

Keep the report short and factual. If something could not be done, say what blocked it.
