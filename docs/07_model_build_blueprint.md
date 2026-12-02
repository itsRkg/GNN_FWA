# 07 · Model build blueprint: signals, M2 / M3 / M4

Status: **draft v0**, 1 Dec 2026 (Session 8). Follows `06_tech_requirements.md` (stack, compliance, T1–T9). Starting values such as batch sizes and fan-outs are **suggestions to tune**, not results.

---

## 0. The one idea: compute once, use three times

Every 360 view and peer comparison is computed **once** as a dated ("as-of") table. The same row is then used for:

```
                         ┌──► (1) INSIGHTS  : Hospital 360 / Claim 360 / peer tables, dashboards, HTML
 signal tables (as-of) ──┼──► (2) FEATURES  : columns in claim_features_asof → M2 / M3 / M4
                         └──► (3) REASONS   : the evidence text behind a SHAP reason ("cost index 1.9× city peers")
```

So the investigator report, the model input and the explanation always show the **same number**. That keeps the reasons honest and saves building things twice.

---

## 1. Signal catalogue: report vs feature

### 1.1 Claim 360

| Signal | (1) Reported as | (2) Feature on the claim | Available at |
|---|---|---|---|
| Days since policy inception | Timeline strip | `days_since_inception`, `early_30/90/180` flags | intimation |
| Intimation lag (negative = planned) | Timeline | `intimation_lag_days` | intimation |
| Length of stay vs ICD peers | "LOS 9 days vs 3 typical for K80-K87" | `los_days`, `los_robust_z_icd` | intimation (if DOD known) **[CONFIRM T5]** |
| Amount vs peers (ICD block × city × hospital tier) | "₹1.8L vs ₹0.9L median" | `amount_ratio_peer`, `amount_pctile_peer` | intimation |
| Sum-insured use | Bar | `claimed_to_si` | intimation |
| Member history | Prior claims list | `member_prior_claims_12m`, `member_prior_amount_12m`, `days_since_member_last_claim` | intimation (past claims only) |
| Policy context | Card | business type, `ped_flag`, health indicators, SI bucket, product | issuance |
| Possible non-disclosure | Signal row | `nondisclosure_flag` (early claim + chronic ICD + indicator = 0) | intimation |
| Extension chain | Chain diagram | `extension_no`, `chain_amount_so_far` (earlier links only) | intimation |
| Review signals tripped | Signal list | the six 0/1 flags + `signal_count` | intimation |

### 1.2 Hospital 360 (feature = value for *this claim's* hospital, as of the scoring month)

| Signal | (1) Reported as | (2) Feature |
|---|---|---|
| Volume and trend | Monthly chart | `hosp_claims_90d`, `hosp_growth_qoq` |
| Cost index for this ICD block vs city peers | Cost table | `hosp_cost_index_icd` (shrunk toward 1) |
| LOS index for this ICD block | LOS table | `hosp_los_index_icd` |
| Early-claim share | KPI | `hosp_early90_share` |
| Agent concentration | Top-agents table | `hosp_agent_hhi`, `hosp_top_agent_share` |
| ICD mix shift | Mix chart | `hosp_icd_mix_shift` (distance between this quarter's and last year's ICD mix) |
| **Past fraud rate** (labels known before the scoring date) | KPI (internal only) | `hosp_fraud_rate_shrunk` (target-encoded, shrunk, time-cut; §2) |
| Peer cluster | "Behaves like cluster C3" | `hosp_cluster_id`, `hosp_dist_to_centroid` |

### 1.3 Agent / sales hierarchy 360 and peer comparison

| Signal | (1) Reported as | (2) Feature (for this claim's agent and their bosses) |
|---|---|---|
| Early-claim rate vs siblings (same boss) | Watch-list table | `agent_early90_rate`, `agent_vs_sibling_ratio` |
| Loss ratio vs siblings | Watch-list | `agent_lr_shrunk` (claims decided before the date) |
| Lift with this claim's hospital | Lift table (existing B3) | `agent_hosp_lift_shrunk` |
| Book concentration | Card | `agent_hosp_hhi` |
| Past fraud rate of the agent's policies | KPI | `agent_fraud_rate_shrunk` (time-cut) |
| Same at BM / AM / RM level | Roll-up tree | `bm_*`, `am_*` versions of the two above |

### 1.4 Graph and soft signals (from GraphFrames / NetworkX / sklearn)

| Signal | (1) Reported as | (2) Feature |
|---|---|---|
| Community (label propagation on the claim–member–hospital–agent graph; Louvain on the agent–hospital projection) | "Part of a 14-node group with 3 earlier fraud labels" | `comm_size`, `comm_fraud_rate_shrunk` (time-cut) |
| Centrality (PageRank, degree) of hospital/agent in projections | Ranking | `hosp_pagerank`, `agent_degree` |
| Anomaly score (Isolation Forest on peer-normalised features) | Score column | `iforest_score` (fit on the training window only) |
| Hospital / agent clusters (k-means or HDBSCAN on profiles) | Cluster map | cluster id + distance to centroid |

---

## 2. Rules that make the signals safe as features

1. **As-of computation.** Simple first: build **monthly snapshots**. The snapshot for month *m* uses only data up to the end of month *m − 1*. Each claim joins the snapshot of its intimation month. This is a one-month lag, it is simple, and it can't see the future.
2. **Outcome-based features need the label date.** A fraud label is known only after investigation. Use a claim's label in a snapshot only if `label_known_date` < snapshot date **[CONFIRM: does a label/decision date exist? If not, use a fixed lag, e.g. claims closed ≥ 6 months before]**.
3. **Leave the claim itself out.** Peer medians and fraud rates exclude the claim being scored.
4. **Shrink small counts.** `shrunk = (k + m·prior) / (n + m)`, as with the lift in B3. A hospital with 1 fraud out of 2 claims is not "50% fraud".
5. **Only `at_issuance` / `at_intimation` fields** as raw inputs (bible D6). Post-decision fields only feed the time-cut outcome features above.
6. **Store everything** in Delta: `snap_hospital`, `snap_agent`, `snap_peer`, `snap_community`, joined into `claim_features_asof`. The 360 screens read the same snapshot tables.

---

## 3. Common training setup (all models)

| Item | Setup |
|---|---|
| Unit | One row/node per **claim** (decide: score parent and extension claims separately, or the episode **[CONFIRM]**) |
| Population | Claims with a fraud / not-fraud label (T2, T3). Unlabelled claims stay in the **graph** as context, but get no loss |
| Split | **By time**: e.g. train = oldest months, validation = next 3 months, test = latest 3 months. Never random |
| Imbalance | Class weights (`scale_pos_weight` / `pos_weight` ≈ negatives ÷ positives). No SMOTE (it breaks graph structure and time) |
| Tuning | On validation only; touch the test set **once** per model |
| Calibration | Isotonic regression fit on validation scores |
| Tracking | MLflow: params, metrics, feature list, data snapshot date, model artefact |

### 3.1 The 65% figure (likely recall on fraud labels)

Recall alone can always be pushed up by flagging more claims (flag everything → 100% recall). So the fair comparison is **recall at the same alert volume** (or the same precision) as the current model:

- Get from the current model: on the test period, **how many claims it flagged** and how many of the frauds it caught (65%).
- Report for our models: **recall at that same number of flagged claims**, plus precision, PR-AUC and the full precision–recall curve.
- Headline sentence: "At the same review workload, M2 catches X% of frauds vs 65%."

---

## 4. M2: gradient-boosted trees + graph features

**What it is:** one table, one row per labelled claim, ~100–200 columns (claim + policy + member + sourcing + hospital/agent snapshot + peer + graph + soft signals). LightGBM learns the combinations.

| Component | Tool |
|---|---|
| Feature build | PySpark jobs → snapshot tables → `claim_features_asof` (Delta) |
| Graph features | GraphFrames (label propagation, PageRank, connected components) on monthly graph snapshots; NetworkX for projections |
| Soft signals | sklearn (IsolationForest, KMeans/HDBSCAN) fit on the training window, applied forward |
| Model | LightGBM (or XGBoost; `xgboost.spark` if the table is too big for the driver) |
| Reasons | SHAP `TreeExplainer` → top 5 → templates + evidence from the snapshot row |

**Training:** no mini-batching. Load the labelled table to pandas on the driver (hundreds of thousands of rows × 200 columns is a few GB at most), train with early stopping on the validation PR-AUC. Starting values: `num_leaves` 31–63, `learning_rate` 0.03–0.05, `min_child_samples` 50+, `feature_fraction` 0.7, `scale_pos_weight` set from the class ratio.

**Ablation to report:** M1 (no graph/peer/soft features) vs M2. This shows what the "graph thinking" adds, even before any GNN.

---

## 5. M3: heterogeneous GNN (PyG, CPU)

### 5.1 Graph

| Node type | Input features | Time |
|---|---|---|
| `claim` | **The same `claim_features_asof` row as M2** (scaled numerics + embedded categoricals) | intimation date |
| `member` | age band, gender, health indicators, `ped_flag` | static (0) |
| `policy` | business type, SI bucket, product, premium, issue month | issue date |
| `hospital` | static attributes only (city, tier, type) | static |
| `agent` (SalesPerson) | static attributes only (channel, role, tenure if available) | static |
| `icd_block` | one-hot / learnable embedding | static |

Edges (each with a reverse edge, added with `ToUndirected`): `claim–member`, `claim–policy`, `claim–hospital`, `claim–icd_block`, `policy–agent`, `agent–boss`, `claim–parent_claim`, plus a **shortcut** `claim–agent`. The shortcut lets two layers reach "other claims of the same agent" (claim → agent → claim) instead of four hops.

**Why entity nodes get only static features:** hospital or agent statistics change over time. Putting today's statistics on a hospital node would leak the future into old claims. Instead, the GNN learns the hospital's behaviour from its **earlier claims**, which arrive through message passing. Point-in-time statistics already sit on the claim rows (from §2).

### 5.2 Model

```
per node type:  Linear(in_dim → 64)          # encoders
2 × hetero GraphSAGE layer (to_hetero / HeteroConv, mean aggr), ReLU, dropout 0.2–0.3
claim head:     MLP(64 → 32 → 1) → logit
loss:           BCEWithLogits(pos_weight = neg/pos)   on labelled training claims only
```

Then try `HGTConv` (attention per relation) if SAGE plateaus. Its attention weights also help explanations.

### 5.3 Data batching (the key part)

The full graph sits in RAM (see `06` §11). Training uses **mini-batches of seed claims**, each with a small sampled neighbourhood:

```python
loader = NeighborLoader(
    data,                                   # HeteroData, full graph incl. unlabelled claims
    input_nodes=('claim', train_idx),       # seeds = labelled training claims
    input_time=claim_time[train_idx],       # each seed's intimation date
    time_attr='time',                       # only neighbours with time <= seed time
    temporal_strategy='last',               # prefer the most recent neighbours
    num_neighbors={et: [15, 10] for et in data.edge_types},   # 2 hops; tune
    batch_size=1024, shuffle=True, num_workers=4,
)
```

- **Temporal sampling** means each seed claim only sees claims, policies and edges that existed at its intimation date. This is the GNN version of the as-of rule. With temporal sampling, each seed gets its own subgraph (`disjoint` is switched on automatically).
- **Fan-out caps** (15, 10) stop hub hospitals with thousands of claims from blowing up a batch.
- Validation and test use the **same full graph** with their own seeds and times, so there is no leakage and no separate graph per split.
- New claims at scoring time: add the node and its edges to the graph, then sample around it the same way. The model is inductive, so it can score hospitals and agents it has never seen.
- CPU: set `torch.set_num_threads` to the driver's cores; use `num_workers` for sampling. Ask IT for **`pyg-lib`** as required, not optional: PyG warns that neighbour sampling without it on Linux is deprecated.

**Training loop:** Adam (lr 1e-3, weight decay 1e-5), 20–50 epochs, early stopping on validation PR-AUC, best checkpoint logged to MLflow.

### 5.4 Reasons for M3
`Explainer(model, algorithm=CaptumExplainer('IntegratedGradients'), ...)` on the seed claim's sampled subgraph. This gives the most important neighbour nodes and features, turned into text such as "most influential: Hospital H123 (12 earlier claims in the subgraph), Agent A456".

### 5.5 What M3 must show
M3 vs M2 at the same alert volume (§3.1). If M3 doesn't beat M2, it still adds value as an **embedding source for M4**.

---

## 6. M4: hybrid

Do these in order; stop when gains stop.

| Option | How | Watch out |
|---|---|---|
| **A. Score blend** (start here) | Logistic regression (or rank average) on `[M2 score, M3 score]`, fit on the **validation** set | Two models to maintain |
| **B. GNN embeddings into the trees** | Take M3's 64-d claim embedding (before the head), reduce to 8–16 dims (PCA), add as columns to M2's table, retrain LightGBM | **Leakage:** embeddings of training claims come from a GNN that saw their labels, so they look over-predictive. Produce training-row embeddings **out-of-time**: e.g. split the training window into 3 time folds, train the GNN on the earlier folds and embed the next one. Validation/test embeddings come from the GNN trained on all training data |

Reasons for M4: SHAP on the LightGBM. Embedding columns show up as one combined "network context" reason, with the M3 explainer giving the detail.

---

## 7. Hospital and agent identification (secondary output)

1. **Roll-up** of calibrated claim scores per hospital/agent per month: expected frauds (sum of probabilities), ₹ at risk (sum of probability × amount), share of claims above the threshold, trend.
2. Combine with the Hospital 360 / agent watch-list signals in one ranked table, with reasons.
3. If hospital/agent labels exist (T9): same GNN with the seed node type switched to `hospital` / `agent`.

---

## 8. Build order (proposed blocks)

| Block | Output | Done when |
|---|---|---|
| R0 | Column map + label join + time split on real data | Label counts per month; test window fixed |
| R1 | Snapshot tables (claim, hospital, agent, peer) | Point-in-time checks pass (no snapshot uses data after its date) |
| R2 | M0 rebuild + M1 | Same alert volume as current model; recall reported |
| R3 | Graph + soft signals (GraphFrames, sklearn) + M2 + SHAP reasons | M2 vs M1 vs current model table |
| R4 | 360 screens from snapshot tables | Numbers match model reasons |
| R5 | HeteroData builder + M3 | M3 vs M2 table |
| R6 | M4 + hospital/agent roll-up | Final comparison + reason samples reviewed with the investigation team |
