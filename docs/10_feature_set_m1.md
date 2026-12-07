# 10 · Feature set for M1 / M2 (proposed) and pre-training checks

Status: **proposed**, Session 12 (7 Dec 2026). Based on the Phase 3 feature inventory (`phase_3_data_checks_v2.html`, FWA-FILL-00..06) for the **64,374 labelled cashless claims**. Nothing here is approved until checks K1–K6 are run. Model ladder as in bible D31: M1 = tabular GBDT, M2 = M1 + time-safe history/graph features, M3 = GNN.

---

## 0. What the label is (read before judging any metric)

- 27,864 positive / 36,510 negative = **43.3 % positive**. Labels cover only ~15 % of the 432,140 cashless claims in `claim_v0`, so they are **investigated / reviewed claims**. M1 learns "which reviewed claims come out discrepant", not fraud across the whole stream. Scoring all cashless claims later is out-of-population; say so in every result.
- Trivial accuracy (predict all negative) = **56.7 %**. The current model's "65 %" must be compared on the same claims and at the same alert volume (A24, T1).
- `label_known_date` is empty → **no label-based history features in M1**. M2 may use the proxy `intimation_date + 180 days` (docs/09 §9).
- One label source is `PMS_MODEL_RETRAIN_DATA_V4`, which looks like the current model's retrain data. **ASK:** are those labels investigation outcomes, or partly the current model's flags? K6 checks the positive share by source × year.

## 1. Findings in the inventory that change the plan

| # | Finding | Consequence |
|---|---|---|
| F1 | `claim_amount_raw` is null/non-positive in **6.47 % of positives vs 0.04 % of negatives**. `estimate_amount_raw` has **1,814** non-positive rows in scope, the same order as claim amount's 1,818 (incl. 4 nulls) | Zero amounts are almost certainly written **after** the decision (denied → zeroed). The estimate is probably updated on the same claims → likely **not** the intake estimate. K1 decides. Raw zeros must never reach the model |
| F2 | `net_premium` non-positive in **1,806** scoped claims (same order as F1) | Possibly refunds after cancellation of investigated policies. Stays HOLD; K2 |
| F3 | `policy_v0` keeps one NOC row per term, ranked by entry/reporting/sync version. `cancellation_effective_date` is filled for **99.8 %** of scoped claims | If the kept row is the latest one, policy attributes can be post-claim. A 99.8 % filled cancellation date is almost certainly a default value: never interpret it. K2 checks row timing |
| F4 | `treatment_type`: 39.64 pp class fill gap in 2024 | Missingness itself carries the label (source artefact). The same test runs on **every** candidate (K3) |
| F5 | Extension proxy (same member + hospital + admission date): 230 claims, **201 positive (87 %)** | Strong signal and a split-leak risk. Keep each group in one split; build a time-safe "earlier claim, same member + hospital + doa" feature in M2 |
| F6 | Intimation lag: 20.3 % negative (planned), 39.9 % same day | For planned cases the recorded `doa` may be the actual admission, unknown at intimation. Use `expected_doa` for the intimation-time version (K4) |
| F7 | `days_from_term_start_to_intimation`: 50 negative | Inspect `term_match_status`; set to null + flag |
| F8 | Health fields: first health version after admission for 38,219 / 66,914 health-linked claims | Excluded (agrees with the report) |

## 2. Feature tiers

### Tier A: M1a, train first (issuance / intake attributes, low leak risk)

| # | Feature | Source | Treatment |
|---|---|---|---|
| A1 | `age_candidate` | Phase 3 derived | numeric |
| A2 | `product_code` | policy_v0 | categorical; codes with < 50 train claims → `OTHER` |
| A3 | `business_type` | policy_v0 | categorical |
| A4 | `sum_insured` | policy_v0 | numeric (log1p); 1 non-positive → null |
| A5 | `pricing_zone` | policy_v0 | categorical (not geography) |
| A6 | `relationship_with_proposer` | member_v0 | categorical, keep nulls |
| A7 | `days_from_term_start` | `intimation_date − matched_term_start` | numeric; negatives → null + flag |
| A8 | `policy_num_renewal_years` | policy_v0 | numeric; continuity proxy for renewals (K5) |
| A9 | `policy_term` | policy_v0 | categorical |
| A10 | `is_proposer` | member_v0 | boolean |

A1–A7 = the report's seven; A8–A10 added (fully filled, issuance-time, cheap).

### Tier B: M1b, each only if its check passes

| Feature | Check | Note |
|---|---|---|
| `estimate_amount` (log), `estimate_to_si` | K1 | Likely the strongest feature, and the biggest leak risk. Non-positive → null only if K1 shows the zeros are not label-driven; otherwise drop or re-pull the first pre-auth estimate |
| `network_status_raw` | K6 | Drop if almost all one value |
| `expected_stay_days` = expected_dod − expected_doa; `planned_flag` = expected_doa > intimation_date | K4 | Intimation-safe replacement for LOS / lag |
| `number_of_members`, `family_type` | K2, K3 | Only if the kept NOC row is not post-claim |
| `icd_level1` (top-N + OTHER), `claim_category` | ASK timing | Provisional or final diagnosis? Run M1b with and without and report both |

### Tier C: M2, time-safe history (from all 432k claims in `claim_v0`, strictly before this claim's intimation; no labels needed)

- Hospital (`hospital_key`): claims in prior 90 / 365 days; share of prior claims within 90 days of term start; median prior estimate (if K1 passes).
- Member: prior claims in 365 days, days since last claim, **earlier claim at same hospital with same doa** (extension indicator, F5).
- Agent (NOC `agent_code`): prior claims on the agent's policies in 365 days, early-claim share.
- Label-based (earlier positives at hospital / agent / pair) only after G1 (docs/09 §9), with the proxy known date.

### Never in M1 / M2

IDs and keys (claim_no, policy_number, policy_id, member_code, source_claim_id, raw hospital_code / ROHINI / hospital_key, raw agent / advisor code) · target and audit (discrepancy_label, selected_label_source, label_*, valid_sources_disagree) · outcome (dod, LOS, claim_amount_raw, cancellation / termination dates, policy_status, transaction / endorsement fields) · full-window `agent_v0` counts · hierarchy codes (sparse, current not at issuance) · `new_channel` (user decision) · `tpa_name` (4 rows), `policy_sk` · member `birth_date` · health fields · match-audit fields (term_match_status, *_candidates, issued_in_pilot) except for filtering and checks.

## 3. Build the frame and run checks K1–K6 (one notebook, about an hour)

Replace the scope filter with the exact Phase 3 scope (row count must be **64,374**) and `{{SCOPED_DQ_TABLE}}` with the Phase 3 table that holds `age_candidate` and `hospital_key`. Not yet run on the real data.

```sql
-- FWA-M1-FRAME | one row per scoped claim: label, Tier A, Tier B inputs, grouping keys
CREATE OR REPLACE TABLE abhi_bi_platform_prod.ga.fwa_m1_frame_v0 AS
SELECT
  c.claim_no,
  c.intimation_date,
  date_format(c.intimation_date, 'yyyy-MM')                 AS intimation_month,
  CAST(l.discrepancy_label AS INT)                          AS y,
  l.selected_label_source,
  -- Tier A
  a.age_candidate,
  p.product_code, p.business_type, p.sum_insured, p.pricing_zone,
  p.policy_num_renewal_years, p.policy_term,
  m.relationship_with_proposer, m.is_proposer,
  datediff(c.intimation_date, c.matched_term_start)         AS days_from_term_start,
  -- Tier B inputs (checks pending)
  c.estimate_amount_raw                                     AS estimate_amount,
  c.estimate_amount_raw / NULLIF(p.sum_insured, 0)          AS estimate_to_si,
  c.network_status_raw,
  datediff(to_date(c.expected_dod), to_date(c.expected_doa)) AS expected_stay_days,
  CASE WHEN to_date(c.expected_doa) > c.intimation_date THEN 1 ELSE 0 END AS planned_flag,
  p.number_of_members, p.family_type,
  c.icd_level1, c.claim_category, c.treatment_type,
  -- grouping / audit only (never features)
  c.member_code, a.hospital_key, c.doa, c.dod, c.expected_doa, c.expected_dod,
  c.claim_amount_raw, c.term_match_status
FROM abhi_bi_platform_prod.ga.claim_v0 c
JOIN abhi_bi_platform_prod.ga.fwa_label_audit_v0 l ON l.claim_no = c.claim_no
JOIN abhi_bi_platform_prod.ga.policy_v0 p
  ON p.policy_id = c.matched_policy_id
 AND p.term_start = c.matched_term_start
 AND p.term_end   = c.matched_term_end
LEFT JOIN abhi_bi_platform_prod.ga.member_v0 m
  ON m.policy_id = c.matched_policy_id AND m.member_code = c.member_code
LEFT JOIN {{SCOPED_DQ_TABLE}} a ON a.claim_no = c.claim_no
WHERE l.label_resolution_status = 'MAPPED';   -- replace with exact Phase 3 scope; expect 64,374 rows, unique claim_no
```

**K1: is the estimate the intake estimate?**
```sql
SELECT y, COUNT(*) AS n,
  ROUND(AVG(CASE WHEN estimate_amount IS NULL OR estimate_amount <= 0 THEN 1 ELSE 0 END), 4)  AS est_missing_or_nonpos,
  ROUND(AVG(CASE WHEN claim_amount_raw IS NULL OR claim_amount_raw <= 0 THEN 1 ELSE 0 END), 4) AS amt_missing_or_nonpos,
  ROUND(AVG(CASE WHEN (estimate_amount IS NULL OR estimate_amount <= 0)
                  AND (claim_amount_raw IS NULL OR claim_amount_raw <= 0) THEN 1 ELSE 0 END), 4) AS both_nonpos,
  ROUND(AVG(CASE WHEN estimate_amount = claim_amount_raw THEN 1 ELSE 0 END), 4) AS est_equals_amt,
  percentile_approx(CASE WHEN estimate_amount > 0 AND claim_amount_raw > 0
                         THEN estimate_amount / claim_amount_raw END, array(0.1, 0.5, 0.9)) AS est_over_amt_p10_p50_p90
FROM abhi_bi_platform_prod.ga.fwa_m1_frame_v0 GROUP BY y ORDER BY y;
```
Verdict: if `est_missing_or_nonpos` differs by class like `amt_missing_or_nonpos`, the estimate is revised after the decision → drop it, or ask which Claimtab row/version is the first pre-auth estimate (check the row-selection rule in FWA-PULL-01A). Also run K3's AUC on `estimate_amount > 0` rows only.

**K2: was the kept NOC row written after the claim?**
```sql
SELECT CAST(l.discrepancy_label AS INT) AS y, COUNT(*) AS n,
  ROUND(AVG(CASE WHEN to_date(p.transaction_date) > c.intimation_date THEN 1 ELSE 0 END), 4) AS row_txn_after_intimation,
  ROUND(AVG(CASE WHEN to_date(p.if_entry_date)   > c.intimation_date THEN 1 ELSE 0 END), 4) AS row_entry_after_intimation,
  ROUND(AVG(CASE WHEN p.net_premium <= 0 THEN 1 ELSE 0 END), 4)                               AS net_prem_nonpos,
  ROUND(AVG(CASE WHEN NULLIF(trim(p.endorsement_type), '') IS NOT NULL THEN 1 ELSE 0 END), 4) AS has_endorsement,
  ROUND(AVG(CASE WHEN p.cancelled_source_rows > 0 THEN 1 ELSE 0 END), 4)                      AS any_cancelled_row,
  ROUND(AVG(CASE WHEN p.sum_insured_values  > 1 THEN 1 ELSE 0 END), 4)                         AS si_changed_in_term,
  ROUND(AVG(CASE WHEN p.member_count_values > 1 THEN 1 ELSE 0 END), 4)                         AS members_changed_in_term
FROM abhi_bi_platform_prod.ga.claim_v0 c
JOIN abhi_bi_platform_prod.ga.fwa_label_audit_v0 l ON l.claim_no = c.claim_no
JOIN abhi_bi_platform_prod.ga.policy_v0 p
  ON p.policy_id = c.matched_policy_id AND p.term_start = c.matched_term_start AND p.term_end = c.matched_term_end
WHERE l.label_resolution_status = 'MAPPED'   -- same scope as the frame
GROUP BY 1 ORDER BY 1;

-- what is in cancellation_effective_date for 99.8 % of claims?
SELECT cancellation_effective_date, COUNT(*) AS n
FROM abhi_bi_platform_prod.ga.policy_v0 GROUP BY 1 ORDER BY n DESC LIMIT 10;
```
Verdict: if many kept rows are after intimation and differ by class, re-pull SI / member count / premium from the issuance row before using them. Product, zone and business type rarely change, so Tier A can go ahead if `si_changed_in_term` is small.

**K3: missingness and single-feature screen (Python, cluster_1)**
```python
import numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score

df = spark.table("abhi_bi_platform_prod.ga.fwa_m1_frame_v0").toPandas()
df["y"] = df["y"].astype(int)
CUT = "2025-07"   # first month of the later block: set from the split proposal
early, late = df[df.intimation_month < CUT], df[df.intimation_month >= CUT]
NOT_FEATURES = {"claim_no","intimation_date","intimation_month","y","selected_label_source","member_code",
                "hospital_key","doa","dod","expected_doa","expected_dod","claim_amount_raw","term_match_status"}

def auc(y, s):
    s = pd.to_numeric(pd.Series(s), errors="coerce"); ok = s.notna()
    if ok.sum() < 100 or y[ok].nunique() < 2: return np.nan
    a = roc_auc_score(y[ok], s[ok]); return max(a, 1 - a)

rows = []
for col in [c for c in df.columns if c not in NOT_FEATURES]:
    miss = df[col].isna() | (df[col].astype(str).str.strip().isin(["", "None", "nan"]))
    gap = miss[df.y == 1].mean() - miss[df.y == 0].mean()
    if pd.api.types.is_numeric_dtype(df[col]) and df[col].dtype != bool:
        a_late = auc(late.y, late[col])
    else:   # category: positive rate learnt on early months, scored on late months
        rate = early.groupby(early[col].astype(str))["y"].mean()
        a_late = auc(late.y.reset_index(drop=True), late[col].astype(str).map(rate).reset_index(drop=True))
    rows.append(dict(feature=col, fill=round(1 - miss.mean(), 4), miss_gap_pp=round(100 * gap, 2),
                     auc_missing=auc(df.y, miss.astype(int)), auc_late=a_late))

screen = pd.DataFrame(rows).sort_values("auc_late", ascending=False)
screen["flag"] = np.where(screen.auc_late > 0.75, "LEAK-SUSPECT",
                 np.where(screen.miss_gap_pp.abs() > 5, "MISSINGNESS-SIGNAL", ""))
display(screen)
```
Rule: one feature alone with AUC > 0.75 on a ~43 % base rate is suspicious until explained. A missingness gap > 5 pp means "missing" carries the label: find out why before using the column.

**K4–K6: quick SQL**
```sql
-- K4 | are expected dates intake values or overwritten with actuals?
SELECT y, COUNT(*) AS n,
  ROUND(AVG(CASE WHEN to_date(expected_doa) = to_date(doa) THEN 1 ELSE 0 END), 4) AS exp_doa_eq_doa,
  ROUND(AVG(CASE WHEN to_date(expected_dod) = to_date(dod) THEN 1 ELSE 0 END), 4) AS exp_dod_eq_dod,
  ROUND(AVG(planned_flag), 4) AS planned_by_expected,
  ROUND(AVG(CASE WHEN to_date(doa) > intimation_date THEN 1 ELSE 0 END), 4) AS planned_by_doa,
  percentile_approx(expected_stay_days, array(0.1, 0.5, 0.9)) AS exp_stay_p10_p50_p90
FROM abhi_bi_platform_prod.ga.fwa_m1_frame_v0 GROUP BY y ORDER BY y;
-- exp_dod_eq_dod near 1 for all claims → expected dates overwritten → hold.

-- K5 | renewal years consistent with business type?
SELECT business_type, policy_num_renewal_years, COUNT(*) AS n, ROUND(AVG(y), 3) AS pos_share
FROM abhi_bi_platform_prod.ga.fwa_m1_frame_v0 GROUP BY 1, 2 ORDER BY 1, 2;

-- K6 | label source artefacts, network status, negative term days, cardinality
SELECT selected_label_source, substr(intimation_month, 1, 4) AS yr, COUNT(*) AS n, ROUND(AVG(y), 3) AS pos_share
FROM abhi_bi_platform_prod.ga.fwa_m1_frame_v0 GROUP BY 1, 2 ORDER BY 2, 1;
SELECT network_status_raw, COUNT(*) AS n, ROUND(AVG(y), 3) AS pos_share
FROM abhi_bi_platform_prod.ga.fwa_m1_frame_v0 GROUP BY 1 ORDER BY n DESC;
SELECT term_match_status, COUNT(*) AS n
FROM abhi_bi_platform_prod.ga.fwa_m1_frame_v0 WHERE days_from_term_start < 0 GROUP BY 1;
SELECT COUNT(DISTINCT product_code) AS products, COUNT(DISTINCT pricing_zone) AS zones,
       COUNT(DISTINCT icd_level1) AS icd_l1, COUNT(DISTINCT claim_category) AS claim_cats
FROM abhi_bi_platform_prod.ga.fwa_m1_frame_v0;
```

## 4. Training and evaluation (M1)

- **Split:** by `intimation_month` per docs/09 §10 (train / validation 6 months / test 6 months). Extension proxy groups (member + hospital_key + doa) go to one split.
- **Model:** XGBoost 3.0.0 (already on cluster_1), `tree_method="hist"`, `enable_categorical=True`, early stopping on validation PR-AUC. No class weights at a 43 % base rate.
- **Metrics:** PR-AUC, ROC-AUC; recall and precision at the current model's alert volume; accuracy at the chosen threshold next to **65 % (current)** and **56.7 % (trivial)**; by month; by label source.
- **Leak guards:** K3 screen; drop-one check on the top 3 features (a collapse means one column carries the model); performance by label source.
- **Reasons:** SHAP top-3 per claim → fixed text templates (D32).

## 5. Fast path

1. **Day 1:** frame + K1–K6 → train M1a (Tier A) → first numbers against 65 % / 56.7 %.
2. **Day 2:** M1b (Tier B features that passed) + SHAP reasons + compare with the current model on the same test claims.
3. **Days 3–4:** M2 history features (Tier C) + G1 graph-signal check (docs/09 §9).
4. GNN (M3) only once M2 is the bar to beat (D31).

Gate note: bible D34 says no model before the graph analysis. Proposal: run M1 (tabular, no graph inputs) **in parallel** with G1. Needs the user's OK.
