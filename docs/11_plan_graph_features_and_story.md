# 11 · Plan: v1 XGBoost → v2 graph features → v3 GNN — checks, build, clustering, collapse, interpretation

Status: **plan, no code yet** (Session 12 cont., 7 Dec 2026). Builds on `docs/07` (model ladder, as-of rules, M3 design), `docs/09` §9–10 (graph-signal check, split) and `docs/10` (feature tiers, K1–K6). Where this file and `docs/07` differ, this file is newer.

---

## 0. The story in one paragraph (what we present)

FWA in cashless health is rarely one bad claim on its own. It is an agent whose new policies all turn into admissions at the same hospital a few weeks after the start date; a hospital that bills the same member twice for one stay; a small group of agents, hospitals and members that keep appearing together. A claim row cannot see these collaborators. **The graph links every claim to its member, policy, hospital and agent, so each claim is scored with what its neighbours did *before* it, and the reason for a flag becomes a small picture an investigator can check.** The XGBoost models are the measuring stick: v1 (no graph) vs v2 (graph features) shows exactly what the graph adds. The GNN comes only if v2 proves the graph carries signal.

---

## 1. Playbook (`docs/08`) vs what Phase 3 delivered

### 1.1 Status per wish-list item

| Side | Item (docs/08 §3) | Status now | Action |
|---|---|---|---|
| Policy | policy no, start/end, tenure, issue date | FOUND | use (keys / timing) |
| Policy | sum insured, business type, product, variant, pricing zone | FOUND | use (Tier A) |
| Policy | plan code/name | PARTIAL (40 %) | optional |
| Policy | premium (GEP) | HOLD (not GEP; net ≤ 0 suspicious) | K2 |
| Policy | STP/NSTP | ASK | ask meaning |
| Policy | first inception / port / continuity | PARTIAL: `POLICY_INCEPTION_DATE`, `FIRST_POLICY_NUMBER` seen in Claimtab discovery, not carried | **re-pull R2** |
| Policy | customer / sourcing city, state | NOT FOUND (only pricing zone, claim policy pincode) | ask; v2 can use hospital vs policy pincode later |
| Policy | waiting periods, coverage rules | NOT FOUND | skip (deferred) |
| Sourcing | agent code, branch code | FOUND | **graph keys** |
| Sourcing | hierarchy ZM/RM/AM/BM codes | PARTIAL (22–61 % fill, current not at issuance) | not for v2; later as `REPORTS_TO` if history appears |
| Sourcing | sub-channel | PRESENT | profile, maybe use |
| Sourcing | agency partner, direct seller, names | NOT FOUND | skip |
| Member | member id, relationship, proposer/payer | FOUND | use |
| Member | age | FOUND (claim-side patient age) | use |
| Member | gender | FOUND in source, NOT PULLED | **re-pull R3** |
| Member | BMI, PED, chronic, smoker | FOUND, HOLD (health version after admission for 38,219 / 66,914) | skip unless an issuance-time version exists |
| Claim | claim, policy, member keys | FOUND | keys |
| Claim | parent / child | NOT FOUND (proxy: same member + hospital + doa) | proxy as edge + feature |
| Claim | hospital ROHINI / code / name / city / state / pincode | FOUND (ROHINI 81 %) | **graph key**, needs reconciliation (G1) |
| Claim | ICD levels, diagnosis text | HOLD (dictionary + timing) | v1b experiment |
| Claim | intimation date, doa, expected doa/dod | FOUND | timing features (K4) |
| Claim | claimed / estimate amount | HOLD (leak, F1) | K1; **re-pull R4** if it fails |
| Claim | HS category, procedure | NOT PULLED | optional R6 |
| Claim | TPA, bank, doctor, balance SI | empty / NOT FOUND | skip |
| Outcome | incurred, status, repudiation / denial / closure dates | inspected, NOT PULLED | **re-pull R1** (label-known date proxy) |
| Label | discrepancy label + source | FOUND | target |
| Label | label known date | NOT FOUND | proxy from R1 |

### 1.2 "Only 10 features" is the wrong count

10–16 is the number of **raw claim / policy / member columns** that are safe today. They were never meant to be the whole model. Most of the model's features are **derived from links between claims**, and those need no new pull:

| Layer | What | Approx. count |
|---|---|---|
| L0 | claim + policy + member attributes (Tier A + B, `docs/10`) | 10–16 |
| L1 | 1-hop neighbourhood history: hospital, agent, member, policy, agent × hospital pair (§5.1) | 25–30 |
| L2 | multi-hop structure: communities, risk propagation, centrality, anomaly (§5.2) | 10–15 |
| **Total** | | **≈ 45–60** |

### 1.3 Cheap re-pulls (ask the office AI; all already seen in discovery)

| Id | What | Why it matters |
|---|---|---|
| **R1** | Claimtab claim status + repudiation / denial / last action / final closure dates (outcome only) | **Label known date proxy.** Every label-based graph feature needs it; otherwise we fall back to intimation + 180 days |
| **R2** | `POLICY_INCEPTION_DATE`, `FIRST_POLICY_NUMBER` | Days since the customer first joined (renewals / ports), continuity |
| **R3** | Customer `gender` | Standard member attribute |
| R4 | First / pre-auth version of the estimate (only if K1 fails) | Recovers the strongest raw feature safely |
| R5 | Hospital master / RPDB crosswalk (ROHINI ↔ internal code) | Hospital node identity (G1) |
| R6 | HS category, procedure (optional) | Treatment context; check timing |

---

## 2. Code layout (Databricks, run from the `.ipynb`)

Each model folder is **self-contained**: the notebook, its `.py` modules and its config sit in the same folder. Folders never import from each other; they talk only through **Delta tables**. So no path errors, and v1 results stay frozen when v2 changes.

```
GNN_FWA_dbx/
├── v1_xgboost_model/                 # L0 only, no graph knowledge → the baseline
│   ├── v1_run.ipynb                  # the only file you run; one section per step
│   ├── config_v1.yaml                # table names, scope filter, split months, features, xgb params
│   ├── utils.py                      # config loader, Spark helpers, table writer, logging
│   ├── checks.py                     # K1–K6, L1–L4 → ga.fwa_v1_checks
│   ├── frame.py                      # ga.fwa_v1_frame (one row per claim, y, split, L0)
│   ├── split.py                      # time split + extension groups kept together
│   ├── train.py                      # XGBoost, early stopping on val PR-AUC, MLflow log
│   ├── evaluate.py                   # PR-AUC, recall@alert volume, accuracy vs 65 % / 56.7 %, by month / source
│   ├── explain.py                    # SHAP → top-3 reasons → text
│   └── reason_templates.yaml
├── v2_graph_features/                # graph build + L1 + L2 + the same trainer
│   ├── v2_run.ipynb
│   ├── config_v2.yaml
│   ├── utils.py                      # copy of v1 (frozen)
│   ├── graph_checks.py               # G1–G5 → ga.fwa_v2_graph_checks
│   ├── build_graph.py                # ga.fwa_node_* / ga.fwa_edge_* (dated)
│   ├── feat_l1_neighbourhood.py      # hospital / agent / member / policy / pair, as-of
│   ├── feat_l2_structure.py          # communities, risk propagation, centrality, anomaly
│   ├── clusters.py                   # case-cluster table + HTML view
│   ├── train.py, evaluate.py, explain.py   # copies of v1 (same params → fair comparison)
│   ├── evidence.py                   # ego-subgraph "case file" per flagged claim (static HTML)
│   └── reason_templates.yaml         # one template per graph feature, with evidence query
└── v3_gnn/                           # only after the v2 gate (§7)
```

Notebook rules: first cell `import os, sys; HERE = os.getcwd(); sys.path.insert(0, HERE)` (on DBR 17.3 the notebook's folder is the working directory; this makes it explicit); config read via `os.path.join(HERE, "config_v1.yaml")`; `%load_ext autoreload` + `%autoreload 2` so edits to `.py` files are picked up without a restart. Outputs go to Delta tables and MLflow, never to local files, except the HTML case files (to a volume).

---

## 3. Checks before any coding of features (each drives a decision)

### 3.1 Data / leak (from `docs/10`): K1–K6
Estimate amount, post-claim NOC row, missingness screen, expected dates, renewal years, label source / network / cardinality.

### 3.2 Label checks

| Id | Check | Decision it drives |
|---|---|---|
| L1 | Positive share by `selected_label_source` × month | If one source or period is mostly positive, the model can learn "which source" instead of FWA → evaluate per source, maybe train per source or reweight |
| L2 | On labelled claims: fill of closure / repudiation dates (R1); gap intimation → closure (p50, p90) | Sets the label-known lag for every label-based graph feature (replaces "+180 days") |
| L3 | Selection: for each hospital, share of its claims that got labelled vs its positive share; labelled vs unlabelled claims on L0 attributes | If labels pile up at "watched" hospitals, "earlier positives at this hospital" partly measures investigator attention → keep structure-only features alongside |
| L4 | Entities with ≥ 5 labelled claims **before** the test window (hospitals, agents, pairs) | Few → label-based graph features are weak; structure features still work |

### 3.3 Graph checks

| Id | Check | Decision it drives |
|---|---|---|
| G1 | **Node identity.** Hospital: internal codes with > 1 ROHINI and reverse; same name + pincode under several keys; share on fallback key (12,048 claims). Agent: top-20 codes by policy count (look for dummy / direct / house codes); claim-side vs NOC agent disagreement. Member: policies per `member_code` (does the id persist across renewals?) | Split hospitals = broken graph; dummy agent codes = fake hubs that connect unrelated claims → merge / drop before building |
| G2 | Degree distribution per node type (p50, p90, p99, max): claims per hospital, policies and claims per agent, claims per member | Sets hub handling: cap, normalise edge weights, sample fan-out |
| G3 | Connectivity on all 432k claims: components, giant-component share; **cold-start rate** = share of labelled claims whose hospital / agent / member has no earlier claim | Tells how many claims the graph can help at all |
| G4 | **Does FWA cluster?** `docs/09` §9 G1–G3, time-cut: lift of "earlier positive at same hospital / agent / member / agent × hospital pair"; plus structure-only version (e.g. early-claim share of agent vs label) | **Go / no-go for graph value.** Lift ≥ 1.5 with n ≥ 500 → label graph features + GNN worth it. Lift ≈ 1 everywhere → the graph's value is interpretation and clusters, not accuracy; say so |
| G5 | Time sanity: every edge dated; no edge used after the scored claim's intimation; no policy issued after its claim | Leak guard for the whole graph |
| S1 | Split (`docs/09` §10): per-split n / positives, extension groups intact | Fix train / val / test months |

---

## 4. The graph: what data goes where

| Node | Key | Rows (approx.) | Carries |
|---|---|---|---|
| Claim | claim_no | 432k cashless (64k labelled) | L0 attributes, intimation date, label (only for loss / time-cut features) |
| Member | member_code | from member_v0 | age band, relationship, gender (R3) |
| PolicyTerm | policy_id + term_start + term_end | 59,916 resolved terms in scope (more with all claims) | product, SI, business type, zone, renewal years |
| Hospital | hospital_key (after G1) | thousands | city, state, pincode (static only) |
| Agent | NOC agent_code | thousands | static only (sub-channel) |
| Branch | branch_code | hundreds | static only |
| ICD L1 | icd_level1 | — | only after the ICD check |

| Edge | From → to | Date |
|---|---|---|
| FILED_BY | claim → member | intimation |
| UNDER | claim → policy term | intimation |
| TREATED_AT | claim → hospital | intimation |
| SOLD_BY | policy term → agent | issue date |
| IN_BRANCH | agent → branch | issue date of first policy |
| INSURED_ON | member → policy term | term start |
| SAME_STAY (proxy) | claim → earlier claim, same member + hospital + doa | intimation of the later claim |
| Projections (derived, weighted, monthly) | agent–hospital (claims from the agent's policies at the hospital), member–hospital, hospital–hospital (shared agents) | snapshot month |

Rules:
- **Unlabelled claims are structure.** All 432k cashless claims shape volumes, degrees and communities; only the 64k labelled claims get a loss.
- **As-of:** member / policy / pair features are exact (only claims with an earlier intimation date, via window functions). Hospital / agent / community features use **monthly snapshots with a one-month lag** (`docs/07` §2). Label information enters only if its known date (L2) is before the snapshot.
- Storage: `ga.fwa_node_<type>` (`id = "<Type>:<key>"`, `idx`, attributes) and `ga.fwa_edge_<type>` (`src`, `dst`, `event_date`, weight). GraphFrames reads `id/src/dst`; PyG later reads `idx`.

---

## 5. Graph features (v2)

### 5.1 L1: neighbourhood history (1 hop, as-of)

| Entity | Features | Why it may point to FWA | Reason evidence |
|---|---|---|---|
| Hospital | claims 90 / 365 d, quarter-on-quarter growth; share of its claims within 90 d of term start; share from new-business policies; share planned (expected doa > intimation); distinct agents sending claims; top-agent share / agent HHI; median estimate (if K1 ok); prior positive rate (shrunk) | Early-claim farms, sudden volume, one agent feeding one hospital | "Hospital H: 42 % of its last-year claims came within 90 days of policy start (city peers 11 %)" |
| Agent | policies sold 365 d; claims on their policies; claims per policy; early-claim share; distinct hospitals; hospital HHI; prior positive rate (shrunk) | Agents selling to people who are about to be admitted; book funnelled to few hospitals | "Agent A: 18 of 31 claims on their policies went to one hospital" |
| Member | prior claims 365 d; days since last claim; distinct hospitals; earlier SAME_STAY claim; prior positives | Repeat billing, hospital shopping | "Member also claimed at H 40 days ago with the same admission date" |
| Policy term | claims so far on this term; distinct members claiming | Several family members admitted shortly after start | "3rd claim on this policy in 60 days" |
| Agent × hospital pair | prior claims through the pair; pair lift = pair share ÷ hospital's overall share (shrunk, as in the demo B3); pair prior positives | Collusion nexus (the demo's agent story) | "Agent A's policies send 6.1× more claims to H than expected" |

### 5.2 L2: structure (multi-hop)

| Family | How | Features |
|---|---|---|
| Communities | Monthly Louvain (NetworkX, BSD) on the weighted agent–hospital projection (weights = lift, not raw counts, so big hospitals don't swallow everything); GraphFrames label propagation / connected components on the full graph | community size, # agents / hospitals, prior positive share (shrunk, time-cut), growth; flag "claim's agent and hospital in the same community" |
| Risk propagation | Count earlier-positive claims within 2 hops (via hospital, via agent's policies, via member); hops to the nearest entity with a known positive; personalised PageRank seeded on known positives (as-of) | `pos_within_2hops`, `hops_to_known_positive`, `ppr_risk_hospital`, `ppr_risk_agent` |
| Centrality | PageRank / degree in the agent–hospital projection | how central the agent / hospital is in the referral network |
| Anomaly | Isolation Forest on hospital profiles vs city peers, fit on the training window only | `hosp_anomaly_score`, hospital cluster id + distance to centroid |
| Embeddings (experiment) | node2vec / GNN embeddings | **not** in the interpretable v2 model; only for v3 / M4 |

### 5.3 Ablation (the headline result)

Same split, same trainer, same alert volume:

| Run | Features | Answers |
|---|---|---|
| v1 | L0 | baseline without the graph |
| v2a | L0 + L1 structure-only (no labels) | does linking claims help? |
| v2b | + L2 structure-only | does multi-hop structure help? |
| v2c | + label-based graph features | does "known fraud nearby" help (with the selection caveat L3)? |

Report PR-AUC, recall at the current model's alert volume, and **"graph-caught" claims**: positive, below threshold in v1, above in v2. These are the examples for the presentation.

---

## 6. Clustering: what it is for

**Three uses:**
1. **Case clusters for investigators** (the visual centrepiece): groups of agents + hospitals + members that keep appearing together, ranked by prior positive share and money at risk.
2. **Features:** community-level risk gives context that a 2-hop model (or a single row) cannot see.
3. **Explanation:** "this claim sits in community C: 5 agents, 3 hospitals, 120 claims, 61 % discrepant so far".

**Does clustering help the GNN?** Not as a requirement. A 2-layer GNN only sees 2 hops; community features (given as claim / entity inputs) add the wider context. Cluster-GCN (clustering used for mini-batching) is not needed at our size: the full graph fits in driver memory (`docs/06` §11). After training, clustering the GNN's embeddings is a **check and an explanation tool**: if the clusters line up with hospitals instead of with FWA patterns, the model has learned "which hospital" (see §7).

**Pitfalls and fixes:**
- Unstable results run to run → fix the seed, compare months with the adjusted Rand index, report only stable communities.
- Hubs swallow communities → drop dummy agent codes (G1), weight edges by lift, cap very large hospitals.
- Time → recompute monthly from past-only edges; never one community run on all data.
- Licences: NetworkX Louvain and GraphFrames are fine; no igraph / leidenalg (GPL, D30).

---

## 7. GNN (v3): when, and the "collapse" problem

**Gate:** start v3 only if G4 shows lift and v2b / v2c beat v1. The GNN must then beat v2 (D31).

**What "collapse" means here (three different things):**

| Kind | What happens | Why it matters for FWA |
|---|---|---|
| Over-smoothing | With deep or mean aggregation, all claims around a big hospital get nearly the same embedding | The model can't tell claims at the same hospital apart |
| Neighbour domination ("guilt by association") | The claim's embedding ≈ its hospital's or agent's risk; the claim's own data is drowned | Honest claims at a "bad" hospital get flagged: the main business and fairness risk |
| Dimensional collapse | (Only if we try self-supervised / contrastive pretraining) embeddings use only a few dimensions | Embeddings carry little information |

**Prevention (design choices):** 2 layers only; GraphSAGE with a separate self weight (root weight) and/or Jumping Knowledge, so the claim's own features always pass through; per-relation weights (hetero model); temporal neighbour sampling with fan-out caps (15, 10) and dummy hubs removed; the claim node carries its full v2 feature row; dropout, DropEdge, LayerNorm / PairNorm.

**Detection (run every training, log to MLflow):**
1. Mean pairwise cosine similarity of claim embeddings, and the gap between neighbour and distant-node distances (MAD-gap). Rising similarity = smoothing.
2. Effective rank of the embedding matrix (entropy of singular values). Falling = dimensional collapse.
3. **Within-hospital AUC**: AUC computed only among claims of the same hospital (claim-weighted average over hospitals with both classes). If the overall AUC is good but within-hospital AUC ≈ 0.5, the model only learned hospital risk. Run the same check on v2 XGBoost.
4. Cluster the embeddings: purity w.r.t. label vs w.r.t. hospital id.

**Fallback:** v2 (XGBoost + graph features) cannot collapse this way; M4 blends v2 and v3 scores (`docs/07` §6).

---

## 8. Interpretation: the selling point

Tabular SHAP says *what about the claim is unusual* ("estimate high, 12 days after start"). The graph also says *who the claim is connected to* and shows evidence that can be checked. Investigators act on links (agent–hospital collusion, repeat billing, rings), not on feature weights.

**Three layers, most robust first:**
1. **Graph-feature reasons (v2 SHAP).** Each graph feature has a fixed template that pulls the exact numbers from the same snapshot table the model used (`docs/07` §0: compute once, use three times). Example: *"Flagged: agent A's policies send 6.1× more claims to hospital H than expected (31 claims, 9 found discrepant before this one); this member claimed at H 40 days ago with the same admission date."*
2. **Case-file subgraph** (`evidence.py`): for each flagged claim, the ego network as of intimation (claim → member → earlier claims; → hospital → recent claims; → agent → policies → their hospitals), with the path behind the top reason highlighted. Static HTML (pyvis), works on the office laptop.
3. **Cluster view:** the community the claim belongs to, with members, volume and prior positive share.

GNN explainers (Captum / PyG Explainer) come only with v3 and only as supporting evidence: they are less stable than SHAP on explicit graph features.

**Honesty points to state up front:** "earlier positives nearby" partly reflects where investigators already looked (L3), so we show structure-only reasons as well; small counts are shrunk; every number traces back to rows.

**Presentation flow (6 slides):**
1. The blind spot: one claim row vs the same claim with its agent, hospital and member links.
2. The graph: one picture, node and edge types, all 432k claims as context.
3. Does FWA cluster? G4 lift chart (hospital / agent / pair / member).
4. Ablation table v1 → v2a → v2b → v2c at the current model's alert volume.
5. One graph-caught case file (reason text + subgraph).
6. Case clusters (rings view) + roadmap to the GNN, with the collapse checks.

---

## 9. Decisions needed before coding

1. **Ablation framing:** v1 = L0 only (no graph) vs v2 = graph layers. Agree?
2. **Re-pulls R1–R3** now (R4–R6 only if needed). Agree?
3. **Label-known proxy** = closure / repudiation date from R1 (fallback + 180 days).
4. **All 432k cashless claims as graph structure**, labels only on the 64k. Agree?
5. **Gate for v3:** G4 lift + v2 > v1. Agree?
6. **Scoring time = intimation** (T5); expected dates allowed, actual discharge / amounts not.
7. **D34 change:** v1 runs in parallel with the graph checks.
8. The user's own points on XGBoost (pending).

> **Superseded (later in Session 12, see `sessions/decision_log.md` parts 3–5 and `docs/12`, `docs/13`):** hospital node = `hospital_code`; two scoring stages (intimation / final bill); label known date = `dod + 10 days` (A25), so label-based features (v2c) stay; graph scope = all scoped claims from 2022, policy-term nodes only for terms with a claim; re-pulls replaced by `docs/12`; items 1, 4, 7 confirmed; XGBoost confirmed.
