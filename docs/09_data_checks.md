# 09 · Data checks: v0 pull → final modelling scope (v1)

**For:** the AI assistant on the office laptop (Databricks workspace), working with Risheek.
**From:** Risheek, project GNN_FWA. Version 0.1, 7 Dec 2026. Follows `docs/08_data_pull_playbook.md` (the v0 pull is done).
**Your job:** write one Databricks SQL notebook that (1) re-checks the v0 tables, (2) checks the fraud labels, (3) builds the **modelling scope table** `fwa_scope_claim_v1`, (4) runs data-quality checks on that scope, (5) screens every candidate column so we can decide **which features to select**, (6) checks whether the graph carries fraud signal, and (7) proposes a time split. Risheek runs the cells and pastes results back; you interpret them and fill the report in §11.
**You do not** train models, engineer features or change the label mapping.

---

## 0. Rules (read first, follow always)

1. **Never invent.** Table names, column names, code values and meanings come from `DESCRIBE` and from query results only. If you cannot find something, write `NOT FOUND`; if the meaning is unclear, write `ASK`. In this file, `<angle_brackets>` are placeholders you fill from the column map (Phase 0). Never guess a placeholder.
2. **Never overwrite v0.** Only `SELECT` from source tables and from every `*_v0` table. New tables must end in `_v1` and live in `abhi_bi_platform_prod.ga`. Before any `CREATE OR REPLACE`, check that the target name ends in `_v1`.
3. **Delta tables, not views.** The v0 run hit memory/resource limits when Spark evaluated a chain of views. Build from the saved `*_v0` Delta tables, materialise every new table with `CREATE OR REPLACE TABLE … AS`, one table per cell. First pass: run one cell at a time.
4. **Filter early.** The scope is small (~64k claims). In Phase 2, start from the labelled claim keys and join the big tables (`member_v0` 9.2M rows, `agent_v0` 4.2M rows) to them, with `/*+ BROADCAST(<small side>) */`. Every later phase runs on the small scope table.
5. **Aggregates only leave Databricks.** Reports contain counts, shares, column names and low-cardinality code values (≤ 50 distinct). No row-level member, claim, agent or hospital data, no person or hospital names. Example keys (max 3) stay inside the notebook.
6. **One results table.** Every check writes its numbers to `ga.fwa_dq_v1` (schema in §3) as well as displaying them, so the whole run exports as one table.
7. **Status per check:** `PASS` / `WARN` / `FAIL` / `ASK` / `INFO`. Use the thresholds given; where none is given, `INFO`.
8. **Unlabelled ≠ negative.** A claim with no label source, or with a source record but no mapped status, is **unknown**, never a negative. Never count it as 0.
9. **Do not change the label mapping.** Report raw values next to the mapped class; Risheek decides changes.
10. **Do not compute or publish agent claim rates** in this step (alternate term end dates inflate the denominator; see §1).
11. **SQL in this file is a template.** It has not been run against these tables. If Databricks returns a syntax error, fix the syntax and keep the logic; if the logic cannot work with the real columns, say why.
12. **Hard stops** (stop and report before continuing): (a) a baseline count in Phase 0 differs from §1; (b) `fwa_scope_claim_v1` has duplicate `claim_id`s; (c) a key column needed for the scope join is `NOT FOUND`. Everything else: flag it and carry on.

---

## 1. What we already know (v0 run, `FWA-PULL-00`)

Window: **1 Jan 2022 – 31 Aug 2026.** Tables in `abhi_bi_platform_prod.ga`.

| Area | Known number | Meaning |
|---|---|---|
| Claims | 432,140 intake rows = final rows = distinct claims | grain OK |
| Policy term | 431,936 resolved (99.95%): 430,684 exact, 1,252 by unique DOA fallback with an insured member. 204 unresolved: 200 no term, 3 multiple exact, 1 multiple DOA | |
| Policy term | 985 admissions fall outside the claim-reported term | separate from the 204; do not add them |
| Member | 9,249,927 rows = distinct insured pairs; 1,722 absent from `mapping_key_data`; 28 matched terms with no insured pair; 3 claims with missing member key | `fact_policy_membership` = roster; mapping = cross-check |
| Member DOB | null for 709,898 insured pairs (7.67%): 708,361 conflicting across customer versions, 1,537 no usable DOB | counts of insured pairs, not people or claims |
| Agent exposure | 4,187,528 rows = distinct term keys; covers all 431,936 resolved claims. 4,165,195 term rows issued in window; 16 with missing/conflicting NOC agent code | |
| Agent exposure | Of issued-in-window terms: 281,217 with a resolved claim, 20 with unresolved claim evidence, 3,883,958 with neither | "no claim in this pull", not "never claimed" |
| Agent exposure | 15,978 issued term rows flagged for alternate end dates | flagged **rows**, not extra exposures |
| Labels | 64,399 usable mapped labels: **27,882 positive, 36,517 negative** (43.30% positive among mapped only) | |
| Labels | 243,186 no label source · 124,547 source record but no mapped status · 8 within-source conflict | 367,741 unmapped claims are **not** negatives |
| Labels | "zero valid-source disagreements" reported | not proof until we know how many claims have valid labels in > 1 source |

Input tables:

| Pull | Data table | Check table |
|---|---|---|
| Claim | `ga.claim_v0` | `ga.fwa_check_claim_v0` |
| Policy | `ga.policy_v0` | `ga.fwa_check_policy_v0` |
| Member | `ga.member_v0` | `ga.fwa_check_member_v0` |
| Agent exposure | `ga.agent_v0` | `ga.fwa_check_agent_v0` |
| Label audit | `ga.fwa_label_audit_v0` | `ga.fwa_check_label_v0` |

---

## 2. Scope decisions (Risheek, 7 Dec 2026)

| # | Decision |
|---|---|
| SC1 | **Model rows = claims with a usable mapped label** (expected 64,399 = 27,882 positive + 36,517 negative). Claims with no label source, no mapped status, or a within-source conflict are out of the model rows. |
| SC2 | **Policies = terms issued in the window (1 Jan 2022 – 31 Aug 2026) with their sourcing agent** (the 4,165,195 issued-in-window terms in `agent_v0`). A labelled claim stays in scope only if its resolved term was issued in the window. **Report how many labelled claims and positives this removes, by intimation year (F1).** Claims early in the window sit on terms issued before 2022, so the loss may be concentrated in 2022; Risheek decides after seeing F1. Build the table with a flag `term_issued_in_window` so both options stay possible without a rebuild. |
| SC3 | A scope claim must have a **resolved policy term** (exact or unique DOA fallback) and a sourcing agent code. |
| SC4 | **Nothing is deleted.** Unlabelled claims and out-of-scope terms stay in the v0 tables as context for later count-based features (hospital volume, agent book size). They are not model rows. |
| SC5 | **Scoring moment = claim intimation** (assumption until the business confirms). A column can be a feature only if it is known at issuance or at intimation. |
| SC6 | **Outcome columns are never features:** incurred/paid amounts, claim status, repudiation/denial/closure/last-action dates, investigation and label fields, anything updated after the claim decision. |

---

## 3. Output tables you create

| Table | Grain | Purpose |
|---|---|---|
| `ga.fwa_dq_v1` | one row per check result | all check numbers (export this) |
| `ga.fwa_scope_claim_v1` | one row per in-scope claim | the modelling scope: keys, dates, label, flags, candidate feature columns |
| `ga.fwa_feature_screen_v1` | one row per candidate column | feature screening verdicts (Phase 4) |

```sql
-- FWA-CHK-00 setup
DECLARE OR REPLACE VARIABLE win_start DATE DEFAULT DATE'2022-01-01';
DECLARE OR REPLACE VARIABLE win_end   DATE DEFAULT DATE'2026-08-31';

CREATE TABLE IF NOT EXISTS abhi_bi_platform_prod.ga.fwa_dq_v1 (
  run_ts   TIMESTAMP,
  phase    STRING,   -- P0, L, F, Q, G, S
  check_id STRING,   -- e.g. L6
  metric   STRING,   -- e.g. 'label_coverage_pct'
  segment  STRING,   -- e.g. '2023-04' or 'positive' or 'ALL'
  value    DOUBLE,
  n        BIGINT,
  status   STRING,   -- PASS / WARN / FAIL / ASK / INFO
  note     STRING
);
```

Re-running a check must not duplicate rows: every check cell starts with `DELETE FROM abhi_bi_platform_prod.ga.fwa_dq_v1 WHERE check_id = '<id>';` then `INSERT INTO … SELECT current_timestamp(), …`.

Notebook: name it `09_data_checks`, one cell per check, each cell headed `-- FWA-CHK-<check_id> | <one-line purpose>`.

---

## 4. Phase 0 — Orientation and baseline (no new data tables)

**P0.1 Describe.** `DESCRIBE TABLE` all ten input tables. Build the **column map** (report §11, item 2): `table | column | type | meaning (from values, not the name) | available_at | evidence`. `available_at` ∈ `key` · `issuance` · `intimation` · `outcome` · `label` · `unknown`. A column is `outcome` if it is a decision, payment, closure, investigation or status field, or is computed from one. If you cannot tell from the values whether it was known at intimation → `unknown` + `ASK`.

**P0.2 Reuse.** Read the five `fwa_check_*_v0` tables. Do not recompute what they already hold; cite them.

**P0.3 Baseline re-count** (hard stop on any mismatch). Write each into `fwa_dq_v1` with `phase = 'P0'`:

| id | Count | Expected |
|---|---|---|
| B1 | rows and distinct claim ids in `claim_v0` | 432,140 / 432,140 |
| B2 | claims with usable mapped label; positive; negative | 64,399 / 27,882 / 36,517 |
| B3 | claims with resolved term | 431,936 |
| B4 | rows and distinct insured pairs in `member_v0` | 9,249,927 / 9,249,927 |
| B5 | rows and distinct term keys in `agent_v0` | 4,187,528 / 4,187,528 |
| B6 | issued-in-window term rows | 4,165,195 |

**P0.4 Keys.** Name the exact column(s) for each, with status `FOUND` / `ASK`: claim id · parent claim id (or the rule v0 used) · term key on the claim and in `agent_v0` · term issue date, start date, end date · policy number · member key · hospital key (ROHINI / hospital code) · sourcing agent code · label columns (mapped class, raw value, source, **label date**) · the date column that defines the v0 window.

---

## 5. Phase 1 — Label checks (`phase = 'L'`)

Run on `fwa_label_audit_v0` joined to `claim_v0` by claim id.

| id | Check | Report | Flag |
|---|---|---|---|
| L1 | **Raw value → mapped class**, per label source: `label_source, raw_value, mapped_class, n` (full list; it is small) | table | `ASK`: Risheek confirms what "positive" means (fraud? discrepancy? technical repudiation, e.g. claim outside policy period?) |
| L2 | The **124,547 "source record, no mapped status"**: raw value counts, and the same by intimation year | table | `ASK`. If many values look like *closed, nothing found*, they may be negatives we are missing; if they look like *pending / open*, they are immature. Do not map them |
| L3 | **Multi-source:** claims with a valid label in ≥ 2 sources; of those, how many agree | n, agree n | `WARN` if multi-source n < 100 (then "zero disagreements" says little) |
| L4 | **Label source × class:** n and positive share per source | table | `ASK` if one source supplies ≥ 90% of one class and ≤ 10% of the other: the class would be defined by which team looked at the claim, not by fraud |
| L5 | **Label date:** which column; fill % by class; days from intimation to label date (median, p90) by class; count with label date < intimation date | numbers | no label date → `ASK` + list proxy candidates (e.g. final closure date). Label date < intimation → `FAIL` (count) |
| L6 | **Per intimation month:** all claims, labelled, positive, negative, label coverage %, positive share % | 56 rows | mark a month `IMMATURE` if its coverage < 50% of the median coverage of 2023-01…2025-12 |
| L7 | **Why investigated:** any column for referral reason / trigger (model alert, rule, random audit, tip-off). Values and counts by class. Also: is the **current claims model's score or alert flag** stored for these claims? Table, column, coverage on labelled claims | table | never a feature; needed to benchmark against the current model (open question T1) |
| L8 | **Child/extension claims among labelled:** n child claims, n episodes with both parent and child labelled, label agreement within those episodes | numbers | `INFO` |

```sql
-- FWA-CHK-L6 | label coverage and positive share per intimation month
DELETE FROM abhi_bi_platform_prod.ga.fwa_dq_v1 WHERE check_id = 'L6';
INSERT INTO abhi_bi_platform_prod.ga.fwa_dq_v1
WITH m AS (
  SELECT date_format(c.<intimation_date>, 'yyyy-MM') AS ym,
         COUNT(*) AS n_all,
         SUM(CASE WHEN l.<mapped_class> IN (<pos_value>, <neg_value>) AND <not_conflict_condition> THEN 1 ELSE 0 END) AS n_lab,
         SUM(CASE WHEN l.<mapped_class> = <pos_value> AND <not_conflict_condition> THEN 1 ELSE 0 END)                AS n_pos
  FROM abhi_bi_platform_prod.ga.claim_v0 c
  LEFT JOIN abhi_bi_platform_prod.ga.fwa_label_audit_v0 l ON l.<claim_id> = c.<claim_id>
  GROUP BY 1
),
ref AS (
  SELECT percentile_approx(100.0 * n_lab / n_all, 0.5) AS med_cov
  FROM m WHERE ym BETWEEN '2023-01' AND '2025-12'
)
SELECT current_timestamp(), 'L', 'L6', 'label_coverage_pct', ym, 100.0 * n_lab / n_all, n_all,
       CASE WHEN 100.0 * n_lab / n_all < 0.5 * med_cov THEN 'WARN' ELSE 'INFO' END,
       CASE WHEN 100.0 * n_lab / n_all < 0.5 * med_cov THEN 'IMMATURE' END
FROM m CROSS JOIN ref
UNION ALL
SELECT current_timestamp(), 'L', 'L6', 'positive_share_pct', ym,
       CASE WHEN n_lab > 0 THEN 100.0 * n_pos / n_lab END, n_lab, 'INFO', NULL
FROM m;
```
(The label audit table is assumed to have one row per claim, as v0 reported; if it has one row per claim × source, aggregate it to one row per claim first.)

---

## 6. Phase 2 — Build the scope table (`phase = 'F'`)

**F1 Scope funnel.** One row per step, overall **and by intimation year**: claims kept, positives kept, negatives kept, and for the rows removed at that step: n and positive share.

| Step | Keep claims that… |
|---|---|
| 0 | are in `claim_v0` (432,140) |
| 1 | have a usable mapped label (SC1) |
| 2 | have a resolved policy term (SC3) |
| 3 | have a non-missing, non-conflicting sourcing agent code (SC3) |
| 4 | have a non-missing member key |
| 5 | have a term issued in the window (SC2) |

Flag `WARN` if a step removes > 5% of positives, or if the removed rows' positive share differs from the kept rows' by > 10 percentage points. Step 5 is reported but the table is built **after step 4**, with `term_issued_in_window` as a column (SC2).

**F2 Build `fwa_scope_claim_v1`.** Columns, in this order:

- **Keys:** `claim_id`, `parent_claim_id` (or episode id), `is_child_claim`, `term_key`, `policy_number`, `member_key`, `hospital_key` + `hospital_key_type` (`ROHINI` / `CODE` / `NONE`), `agent_code`, and the hierarchy codes the policy/agent table carries.
- **Dates:** `intimation_date`, `intimation_month` (`yyyy-MM`), `doa`, `dod`, `term_issue_date`, `term_start_date`, `term_end_date`.
- **Label (prefix `lbl_`):** `y` (1 = positive, 0 = negative), `lbl_source`, `lbl_raw_value`, `lbl_date`.
- **Flags:** `term_match_type` (`EXACT` / `DOA_FALLBACK`), `term_issued_in_window`, `doa_outside_term`, `member_on_roster`, `dob_status` (`OK` / `CONFLICT` / `MISSING`), `alt_end_date_flag`.
- **Candidate feature columns:** every column from the column map tagged `issuance` or `intimation` on the claim, policy/term, member and agent tables, with its v0 name. Columns tagged `unknown` go in too, so Phase 4 can screen them.
- **No outcome columns.** Incurred amount, status, closure/repudiation/denial dates etc. stay in v0; join them only inside a check when needed (Q5).

```sql
-- FWA-CHK-F2 | build scope table (shape only; names from the column map)
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_scope_claim_v1 AS
WITH l AS (   -- small side first: usable mapped labels only
  SELECT <claim_id> AS claim_id,
         CASE WHEN <mapped_class> = <pos_value> THEN 1 ELSE 0 END AS y,
         <label_source> AS lbl_source, <raw_value> AS lbl_raw_value, <label_date> AS lbl_date
  FROM abhi_bi_platform_prod.ga.fwa_label_audit_v0
  WHERE <mapped_class> IN (<pos_value>, <neg_value>) AND <not_conflict_condition>
),
c AS (
  SELECT /*+ BROADCAST(l) */ cl.<claim_id> AS claim_id, cl.<term_key> AS term_key, cl.<member_key> AS member_key,
         cl.<intimation_date> AS intimation_date, cl.<doa> AS doa, cl.<dod> AS dod,
         -- … claim-side candidate columns
         l.y, l.lbl_source, l.lbl_raw_value, l.lbl_date
  FROM abhi_bi_platform_prod.ga.claim_v0 cl
  JOIN l ON l.claim_id = cl.<claim_id>
  WHERE cl.<term_key> IS NOT NULL AND cl.<member_key> IS NOT NULL
),
a AS (
  SELECT <term_key> AS term_key, <agent_code> AS agent_code, <issue_date> AS term_issue_date,
         <start_date> AS term_start_date, <end_date> AS term_end_date,
         CASE WHEN <issue_date> BETWEEN win_start AND win_end THEN 1 ELSE 0 END AS term_issued_in_window
         -- … policy/agent candidate columns, hierarchy codes
  FROM abhi_bi_platform_prod.ga.agent_v0
  WHERE <term_key> IN (SELECT term_key FROM c)
)
SELECT c.*, a.* EXCEPT (term_key)  -- then member columns via the same pattern
FROM c
JOIN a ON a.term_key = c.term_key
WHERE a.agent_code IS NOT NULL;
```

**F3 Integrity** (hard stop on failure): `COUNT(*) = COUNT(DISTINCT claim_id)`; row count = funnel step 4; `y` only 0/1; every join kept the row count (fan-out check after each join, as in `docs/08` B3). Report rows, positives, negatives, and rows with `term_issued_in_window = 1`.

---

## 7. Phase 3 — Data quality on the scope (`phase = 'Q'`)

Every check on `fwa_scope_claim_v1`, reported **overall and by class (y = 1 / y = 0)**.

| id | Check | Report | Flag |
|---|---|---|---|
| Q1 | Fill % per column, overall, by class, and by intimation year | table | fill differs by class by ≥ 20 pp → `ASK` (possible leak: filled only after investigation) |
| Q2 | Join coverage: member on roster; hospital key type (ROHINI / code / none); ICD level 2 present; agent code; hierarchy codes per level, by channel | % | < 95% → `WARN` |
| Q3 | Date order: `term_issue_date ≤ doa ≤ dod`; `intimation_date < term_issue_date`; `doa_outside_term` n and positive share | n, % | violations > 2% → `WARN`. If `doa_outside_term` positive share ≥ 95% → `ASK` (label may be a technical repudiation, not fraud) |
| Q4 | **Intimation lag** = `datediff(intimation_date, doa)`: % < 0, % = 0, % > 0, median, by class. For lag < 0: % with `dod` filled | % | If `dod` is filled for many claims intimated before admission, `dod` was written later → **LOS is not known at intimation** → `dod`/LOS cannot be features (S9-C6) |
| Q5 | Amounts: claimed ≤ 0 or null; p10/p50/p90 claimed by class. Join `claim_v0` for incurred > claimed (count only) | numbers | `INFO` |
| Q6 | ICD format: pattern counts for level 2 and level 1 (length, dot, letters); level 1 = first 3 chars of level 2 | % | `INFO` |
| Q7 | **DOB / age on scope:** `dob_status` counts by class; claim-side patient age fill and % castable to a number in 0–110; for `CONFLICT` rows, how many have **exactly one** DOB version consistent with claim-side age (± 1 year at `doa`) | n, % | Report the candidate resolution count; **do not** take `MAX(DOB)` or the current row |
| Q8 | Child claims: % children whose parent is in `claim_v0`; parent also in scope; same member / term / hospital as parent | % | `INFO` |
| Q9 | Alternate end dates: scope claims with `alt_end_date_flag = 1`; group `agent_v0` terms by (`policy_number`, `term_start_date`) → distribution of distinct end dates (1, 2, 3+) | n | report only, no fix |
| Q10 | Hierarchy: are hierarchy columns the mapping **at issuance** or **current**? Evidence (as-of date column, history table, `current_` prefix) | text | `ASK` if current only |
| Q11 | Members with ≥ 2 scope claims; members with both a positive and a negative claim | n | `INFO` |
| Q12 | Possible duplicate claims: same member + hospital + `doa`, different claim id (not parent/child) | n, positive share | `INFO` |

---

## 8. Phase 4 — Feature screening: what to select (`ga.fwa_feature_screen_v1`)

**Candidates:** every candidate column in `fwa_scope_claim_v1` (tagged `issuance`, `intimation` or `unknown`). Not screened: keys, `lbl_*`, `y`, flags from F2 (they are screened as features in a later session), dates (dates become derived features later, e.g. days from issue to admission; report only their fill).

**One row per column:**

`feature, source_table, data_type (NUM / CAT / DATE / TEXT), available_at, fill_all, fill_pos, fill_neg, n_distinct, top_value_share, auc_value, auc_isnull, max_cat_gap_pp, fill_min_year_pct, fill_max_year_pct, verdict, reason`

- `auc_value` (numeric only): AUC of the raw value against `y`, reported as `greatest(auc, 1 − auc)` (direction-free).
- `auc_isnull`: same, for the 0/1 indicator "value is null".
- `max_cat_gap_pp` (categorical only): largest |positive share of a value − overall positive share| over values with n ≥ 30, in percentage points.
- `fill_min_year_pct` / `fill_max_year_pct`: lowest / highest fill % across intimation years.

**Verdict rules** (apply in this order; the first match wins; this is a recommendation, Risheek decides):

| Verdict | Rule |
|---|---|
| `DROP-OUTCOME` | `available_at = outcome`, or the values show it was written after the claim decision |
| `LEAK-SUSPECT` (ASK) | `auc_value ≥ 0.85`; or \|fill_pos − fill_neg\| ≥ 20 pp; or a value with n ≥ 50 and positive share ≥ 97% or ≤ 3%; or the column is filled only for investigated claims |
| `ID-LIKE` | `n_distinct` > 50% of rows and not an amount → not a direct feature (may be a graph node key) |
| `DROP-CONSTANT` | `top_value_share ≥ 99%` |
| `DROP-SPARSE` | `fill_all < 30%` (if `auc_isnull ≥ 0.60`, say so in `reason`: the missingness itself may carry signal) |
| `UNSTABLE` | `fill_min_year_pct < 0.5 × fill_max_year_pct` (exists only in part of the window) |
| `ASK-MEANING` | `available_at = unknown` |
| `KEEP` | none of the above |

Note on scale: the overall positive share is ~43%. Real single features in claims fraud rarely reach AUC 0.85 alone; a value that high usually means the column was filled by the investigation or the decision.

```sql
-- FWA-CHK-FS1 | numeric AUC per feature (Mann-Whitney with average ranks for ties)
WITH base AS (
  SELECT y, CAST(<num_col_1> AS DOUBLE) AS <num_col_1>, CAST(<num_col_2> AS DOUBLE) AS <num_col_2>  -- … all numeric candidates
  FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1
),
long AS (
  SELECT y, feature, x FROM base
  UNPIVOT (x FOR feature IN (<num_col_1>, <num_col_2>))   -- UNPIVOT drops NULLs by default
),
r AS (
  SELECT feature, y,
         rank() OVER (PARTITION BY feature ORDER BY x) + (COUNT(*) OVER (PARTITION BY feature, x) - 1) / 2.0 AS avg_rank
  FROM long
),
agg AS (
  SELECT feature, SUM(CASE WHEN y = 1 THEN avg_rank END) AS rank_sum_pos, SUM(y) AS p, SUM(1 - y) AS n
  FROM r GROUP BY feature
)
SELECT feature, p, n,
       greatest((rank_sum_pos - p * (p + 1) / 2.0) / (p * n),
                1 - (rank_sum_pos - p * (p + 1) / 2.0) / (p * n)) AS auc_value
FROM agg;
```

```sql
-- FWA-CHK-FS2 | categorical: positive share per value (values with n >= 30)
WITH base AS (
  SELECT y, CAST(<cat_col_1> AS STRING) AS <cat_col_1>, CAST(<cat_col_2> AS STRING) AS <cat_col_2>
  FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1
),
long AS (
  SELECT y, feature, coalesce(v, '<NULL>') AS v FROM base
  UNPIVOT INCLUDE NULLS (v FOR feature IN (<cat_col_1>, <cat_col_2>))
)
SELECT feature, v, COUNT(*) AS n, AVG(y) AS pos_share
FROM long GROUP BY feature, v HAVING COUNT(*) >= 30;
```
Only categoricals with ≤ 50 distinct values go into the report with their values (rule 5); for others report only `max_cat_gap_pp`.

Write `fwa_feature_screen_v1` with `CREATE OR REPLACE TABLE … AS` from these results plus the fill numbers from Q1.

---

## 9. Phase 5 — Does the graph carry signal? (`phase = 'G'`)

The question: is a claim more likely positive when the **same hospital / agent / member / agent–hospital pair** already had a positive claim that was **known before this claim was intimated**? Time-correct: only labels known before the claim count.

`known_date` = `lbl_date`; if no label date exists (L5), use `intimation_date + 180 days` and write `proxy` in `note`.

For each entity E in: `hospital_key`, `agent_code`, `member_key`, `agent_code || '|' || hospital_key`, branch code (if present):

| id | Report per E | Flag |
|---|---|---|
| G1 | three groups of scope claims: *no earlier labelled claim at E* / *earlier labels, none positive* / *at least one earlier positive*; n and positive share per group; lift = share(earlier positive) ÷ share(none positive) | `INFO`; lift ≥ 1.5 with n ≥ 500 in both groups = signal worth modelling |
| G2 | entities with ≥ 10 scope claims; share of all positives in the top 1% and top 5% of entities by positive count | `INFO` |
| G3 | (agent, hospital) pairs with ≥ 5 scope claims: n pairs, distribution of positive share (p50, p90) | `INFO` |

Use a running sum, not a self-join (a self-join on a big hospital explodes):

```sql
-- FWA-CHK-G1 | earlier positives at the same hospital (repeat with E = agent_code, member_key, pair)
WITH s AS (
  SELECT claim_id, y, hospital_key AS e, intimation_date,
         coalesce(lbl_date, date_add(intimation_date, 180)) AS known_date
  FROM abhi_bi_platform_prod.ga.fwa_scope_claim_v1
  WHERE hospital_key IS NOT NULL
),
ev AS (   -- ord 0 = the claim asking "what was known before me?", ord 1 = a label becoming known
  SELECT e, intimation_date AS d, 0 AS ord, claim_id, y, 0 AS pos_inc, 0 AS lab_inc FROM s
  UNION ALL
  SELECT e, known_date AS d, 1 AS ord, CAST(NULL AS STRING), CAST(NULL AS INT), y, 1 FROM s
),
run AS (  -- same-day labels come after the query row (ord), so only strictly earlier labels count
  SELECT *, SUM(pos_inc) OVER w AS cum_pos, SUM(lab_inc) OVER w AS cum_lab
  FROM ev
  WINDOW w AS (PARTITION BY e ORDER BY d, ord ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
)
SELECT CASE WHEN cum_lab = 0 THEN 'no earlier label'
            WHEN cum_pos = 0 THEN 'earlier labels, none positive'
            ELSE 'earlier positive' END AS grp,
       COUNT(*) AS n, AVG(y) AS pos_share
FROM run WHERE ord = 0
GROUP BY 1;
```
(A claim's own label is never counted, because its `known_date` ≥ its `intimation_date` unless L5 found a `FAIL`; if so, exclude those claims here.)

Caveat for the note: investigators may pick claims at hospitals with past fraud, so part of any lift can be **selection**, not fraud. Report the numbers; do not conclude.

---

## 10. Phase 6 — Time split proposal (`phase = 'S'`)

From L6, take the last month that is not `IMMATURE` as `M_end`. Propose:

- **test** = the last 6 mature months up to `M_end`
- **validation** = the 6 months before test
- **train** = 2022-01 up to the month before validation

Rules: split by `intimation_month`; a child claim goes to its parent's split; claims after `M_end` are held out (not used). Report n, positives, negatives, positive share per split, for all scope rows and for `term_issued_in_window = 1` only. `WARN` if any split has < 1,000 positives (then extend test/validation to 9 months and report again). Do **not** write the split into the table yet; Risheek confirms first.

---

## 11. What to hand back (the report)

One markdown report, short and factual, in this order:

1. **Run summary:** notebook name, run date, tables created, any hard stop hit and why.
2. **Column map** (P0.1) and key list (P0.4).
3. **Baseline** B1–B6: expected vs found.
4. **Labels** L1–L8, with the `ASK` items listed first.
5. **Scope funnel** F1 (overall + by intimation year) and F3 integrity numbers.
6. **DQ** Q1–Q12: one line each, value + status.
7. **Feature screen:** count per verdict, then the full `fwa_feature_screen_v1` table (feature, verdict, reason, fill, AUC), with `LEAK-SUSPECT` and `ASK-MEANING` rows first.
8. **Graph signal** G1–G3 table per entity.
9. **Split proposal** (Phase 6).
10. **Top 5 problems** and the open `ASK` questions, each with the evidence (table.column + counts).

Plus two exports: `SELECT * FROM abhi_bi_platform_prod.ga.fwa_dq_v1 ORDER BY phase, check_id, segment` and `SELECT * FROM abhi_bi_platform_prod.ga.fwa_feature_screen_v1`.

If something could not be done, say what blocked it. Do not fill gaps with guesses.

---

## 12. Open questions to answer from the data (answered / `ASK`)

1. What do the positive and negative raw label values mean (fraud, discrepancy, technical repudiation)? (L1)
2. Are the 124,547 "no mapped status" records pending or closed? (L2)
3. Is there a label / decision date? (L5)
4. Why was each labelled claim investigated, and is the current model's alert stored? (L7)
5. How many labelled claims does SC2 (term issued in window) remove, and in which years? (F1)
6. Is `dod` known at intimation? (Q4)
7. Are hierarchy columns at issuance or current? Is the sourcing agent on a renewal term the original seller or the renewal agent? (Q10)
8. Which columns are `unknown` for `available_at`? (P0.1, Phase 4 `ASK-MEANING`)
