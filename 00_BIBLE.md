# 00 · PROJECT BIBLE — read this first, every session

Project: **GNN_FWA**: graphs and GNNs for Fraud, Waste & Abuse in health insurance. Owner: Risheek.
Last updated: **1 Dec 2026 (Session 9, step-by-step session mode, data-first gate)**. If any doc conflicts with §5 / §6 here, **this file wins**.

---

## 1. What we are building now

**Goal (manager meeting, 1 Dec 2026):** a **supervised claim-level FWA classifier with reasons** (why each claim is flagged), on real data in Databricks. It must beat the current claims model (~65%, probably recall on fraud labels, A24) on the same test claims at the same alert volume. Hospital / agent fraud identification is secondary; clustering and soft signals are welcome. A fraud label per claim is expected to exist (T2).

| Piece | Where |
|---|---|
| How each model is built (signals → insights/features/reasons; M2/M3/M4; batching; blocks R0–R6) | `docs/07_model_build_blueprint.md` |
| Tech stack, compliance, cluster_1 install, versions, licences, fallbacks | `docs/06_tech_requirements.md` |
| Status and open questions | `progress_tracker.md` |

**Where we are:** step-by-step design/teaching sessions (D33). Next: **S10** = user brings the final feature list → schema v0.2, fraud-label check, DQ report, initial graph analysis (D34, D37). **No model work before S10 is done.** In parallel, the cluster install (route C + GraphFrames 0.12.3) is specified and replica-tested; waiting for the platform team to install it. Then R0 (column map, label join, time split) on real data.

**Already built (Sessions 3–7, synthetic data with our real column names):** generator → cleaning → NetworkX graph → insights (360s, peer lift, cost index, six review signals) → offline static HTML + manager PDF. This code is reused for the 360/peer signals (`docs/07` §0–1).

---

## 2. Session ritual

**Start:** (1) read this file; (2) read the **top entry** of `handover.md`; (3) read `sessions/session_plan.md` (gates + next step) and the "Next" section of `progress_tracker.md`; (4) open only the doc the next block needs (`docs/07` for model work, `docs/06` for cluster/library work). Never read `archive/` unless a task needs history. (5) Tell the user in 2–3 lines what this session will do; ask if anything is unclear.

**During:** log concerns, ideas, teaching points and decisions in `sessions/decision_log.md` (newest session on top).

**End:** (0) update `sessions/session_plan.md` (done, next, decisions to respect); (1) update `progress_tracker.md` (status, next, open questions); (2) add an entry at the **top** of `handover.md` (template §10) and keep only the **3 newest** entries there; move older ones to the top of `archive/handover_history.md`; (3) if a decision changed, update §5 / §6 here; (4) mirror every changed file to the claude.ai project under `GNN_FWA/<same path>`.

The local folder `C:\Users\rishe\GNN_FWA` is the **source of truth**; the project holds mirrored copies.

---

## 3. How we work (rules)

1. **Simple first.** Build the smallest thing that answers the question, then extend.
2. **Don't hallucinate.** Never invent a column, business rule, code format, version or number and present it as real. Synthetic guesses are marked `[ASSUMPTION]` in code **and** listed in §6. Versions and facts about tools come from an official page or our own test, labelled as such.
3. **Ask when in doubt**, especially about business meaning.
4. **Explain concepts** when introducing them; the user wants to learn, not only receive code.
5. **One block at a time.** Finish its "Done when" checks before the next.
6. **Done means:** runs end-to-end from a clean folder, checks pass, outputs saved, tracker updated.
7. **Planted ground truth** (`data/synthetic/_planted_truth.json`) is read **only** by `src/checks/`.
8. **Leakage tag.** `post_decision` fields (repudiation/denial/closure dates, `incurred_amount`, claim status) are outcomes: fine for portfolio metrics, **never inputs** for scoring a claim. Outcome-based features (past fraud rates) only through the time-cut rules in `docs/07` §2.
9. **Anomaly ≠ fraud.** Outputs are "review signals" with reasons, never accusations or auto-rejections (IRDAI framework, `docs/06` C5).

---

## 4. Environment

| Where | What runs there | Constraints |
|---|---|---|
| **Databricks `abhi-prod-analytics-cluster_1`** (17.3, Spark 4.0.0, Python 3.12.3, CPU) | Real data, snapshots, models, scoring | Install = `requirements/requirements-gnnfwa-cluster1-C.txt` + GraphFrames JAR (`docs/06` §5). Run `notebooks/00a_cluster_diagnose.py`, then `notebooks/00_env_check.py`, then `notebooks/run_all.py`. Data never leaves the workspace (IRDAI). **No Neo4j / graph DB** |
| **Office laptop** | Opens HTML files only | Single self-contained HTML, no CDN |
| **Personal laptop** | Synthetic pipeline, Streamlit (optional) | `requirements.txt` |

**Code rules**
- `src/` must import and run inside a Databricks notebook: no Streamlit in `src/`, paths from `config/settings.yaml`, no Windows paths.
- Python ≥ 3.9 syntax. Fixed seed 42. Data files CSV (synthetic) / Delta (real).
- Synthetic graph = `networkx.MultiDiGraph`; node id `"<Type>:<key>"`, node attr `ntype`, edge attr `etype`. Metrics in pandas.
- On the cluster: libraries only through the pinned files and `docs/06` §9 (change control).

---

## 5. Decision log (in force)

### 5.1 Graph and data model (Session 3 brainstorm, adopted)
| # | Decision |
|---|---|
| D1 | Policy and Claim are **event nodes**; member, hospital, agent, sales person, branch, ICD, channel are entity nodes; measurements are properties |
| D2 | **One `SalesPerson` node type** with a `role` property and `REPORTS_TO` edges (any depth, any channel). The agent is also a SalesPerson (role Agent, key `agent_code`); no Intermediary / Partner node types; any SalesPerson can sell (`SOURCED`: SalesPerson → Policy) |
| D3 | **ICD as a tree**: chapter → block → level1 → level2 |
| D4 | Hospital key priority: `rohinicode` → `hospital_code` → normalised name + pincode |
| D5 | Low-cardinality categoricals (zone, SI bucket, product, TPA, bank name) stay properties |
| D6 | Every field has an `available_at` tag: `at_issuance` / `at_intimation` / `post_decision` / `derived` |
| D7 | The graph is a rebuildable view generated from the YAML config |
| D8 | Early-claim ratio at 30 / 90 / 180 days, always split by business type (fresh / renewal / port) |

### 5.2 Confirmed by the user, 30 Nov – 1 Dec 2026 (synthetic demo)
| # | Topic | Decision |
|---|---|---|
| D9 | Scale | ~20k synthetic policies; sizes in `config/synthetic.yaml` |
| D10 | Demo graph engine | NetworkX |
| D11 | Demo deliverables | Static HTML (office laptop) + Streamlit app (personal laptop, optional) |
| D12 | Incurred amount | `incurred_amount` exists; primary loss metric = Σ incurred ÷ Σ premium (shown as "Loss ratio", D27); `post_decision` |
| D13 | Child claim id | Parent `C1009882`; children `1009882/1`, `1009882/3` (numbers can skip). Parent id = `"C" + part before "/"` |
| D14 | Hierarchy names | ZM, RM, AM, BM are person names (no codes); `area_manager_code`, `current_rm_code`, `current_supervisor_code` exist. SalesPerson key = (role, normalised name) |
| D15 | Name ambiguity | Same name under more than one boss = data-quality red flag (SalesPerson with > 1 `REPORTS_TO`) |
| D16 | Feature list | The 7 photos in the claude.ai project (summarised in `docs/02` §3 and the YAML) |
| D17 | Claim → member | `member_id` is on the claim table → `Claim -FOR_MEMBER-> Member` |
| D18 | Health indicators | Member-level → `Member` properties; policy-level flags are derived |
| D19 | Hierarchy history | Current mapping only. Production fallback (not built): if a person moves, their policies and subordinates map to their boss; if the top boss changes, map each branch to the branch |
| D20 | agent_code vs advisor_code | Assumed different; agent key = `agent_code`; `advisor_code` is a property |
| D21 | "Target columns" | Ignored (Copilot wording in the last photo) |
| D22 | ICD format | `icd_level2` 4 chars, no dot (`K603`); `icd_level1` 3 chars (`K60`); `icd_block` range (`K55-K64`); plus chapter. Synthetic data emits clean codes + description columns |
| D23 | Bank-channel roles | `zonal_manager`, `branch_manager` are Agency only. Axis BB / HDFC BB: `regional_manager` = RSM, `area_manager` = ASM, `current_rm_name` = SM |
| D24 | Planted scenarios | Agent–hospital nexus, expensive hospital, possible non-disclosure, extension chain (`archive/docs/01_scope_and_demo.md` §4) + hierarchy-name ambiguity |
| D25 | PDF report | Simple manager PDF built last from tested outputs; no nexus/ring story (`src/export/build_pdf.py`) |
| D26 | Insights | Simple and explainable: thresholds in `config/insights.yaml`; six rule-based review signals; lift shrunk toward 1; cost index only on cells with ≥ 10 claims; no `post_decision` field in flags |
| D27 | Wording | **Loss ratio** (not ICR), **Early claim rate** (not ECR), **New business** (= fresh), **Port/rollover**, **Number of claims** (one per stay). Early-claim signal uses 90 days. Full list: `archive/docs/b6_change_log.md` |

### 5.3 Proposed in Session 8 (1 Dec 2026) — **pending user confirmation**
| # | Topic | Decision |
|---|---|---|
| D28 | Goal | Supervised claim-level fraud classification with per-claim reasons; beat the current ~65% model on the same test claims and metric (T1). Hospital/agent scoring = roll-up of claim scores unless node labels exist (T9) |
| D29 | Graph store | **No graph database.** Graph = node/edge Delta tables in Unity Catalog, loaded in memory as PyG `HeteroData` / NetworkX / GraphFrames. Everything stays in the Databricks workspace |
| D30 | Stack | **cluster_1, route C**: keep every installed library; remove the CUDA torch 2.15.0 cluster library + GPU leftovers (keep `nvidia-nccl-cu12` for xgboost 3.0.0); add torch 2.14.0+cpu, pyg_lib 0.9.0+pt214cpu (both from the volume), torch_geometric 2.8.1, captum 0.9.0, pyvis 0.3.2, reportlab 4.5.1, simple-icd-10 2.1.1, **graphframes-py 0.12.3 + JAR `io.graphframes:graphframes-spark4_2.13:0.12.3`** (cluster_1 has no GraphFrames); install with `-c requirements/cluster1-observed-constraints.txt`; dedicated access mode. Not torch 2.15 (no pyg_lib); no xgboost-cpu next to xgboost. Replica-tested: 11/11 + run_all. Fallbacks in `docs/06` §5.3 / §10. Avoid GPL (igraph, leidenalg), DGL, PyGOD; never add unpinned cluster libraries |
| D31 | Model ladder | M0 rebuild current model → M1 GBDT → M2 GBDT + time-correct graph/peer/soft features → M3 hetero GNN (PyG, CPU) → M4 hybrid. The GNN must beat M2 |
| D32 | Reasons & eval | Reasons = SHAP top features as fixed templates + graph evidence + Captum for the GNN; stored with score and model version. Time-based split; graph/label features only from claims decided before the scoring date; PR-AUC + recall/precision at the current model's alert volume |

### 5.4 Session 9 (1 Dec 2026) — working mode and data-first gate
| # | Topic | Decision |
|---|---|---|
| D33 | Session mode | Work in **step-by-step sessions** that mix teaching, ideation and building. Two files: `sessions/decision_log.md` (during the session: concerns, ideas, what was taught, decisions; append-only) and `sessions/session_plan.md` (after the session: steps done / next, gates, decisions future sessions must respect). Purpose: no ambiguity, no drifting off track. *(user, confirmed)* |
| D34 | Data before model | No model work (R2+) until: (a) the final feature list is fixed, (b) a data-quality report on real data is reviewed, (c) an initial graph analysis shows whether the graph carries fraud signal. *(user, confirmed)* |
| D35 | Features stay open | The 360 derived features (claim / hospital / agent) are **not final**; more may be added as availability allows. Each derived feature gets a **feature card** (formula, inputs, `available_at`, which 360, why it may indicate FWA, DQ check, status). Adding one later = card + config line. *(proposed by Claude, pending)* |
| D36 | DQ checks mandatory | Run on every real-data pull before graph/feature build. Start list: date order (`issue_date ≤ doa ≤ dod`), **share of intimation lag < 0 (planned)** and its effect on `dod`/LOS availability at intimation, fill rates, key uniqueness, join coverage (claim → policy / member / hospital / ICD), string-typed fields (`patient_age`, `rohinicode`, `hospital_pincode`), amounts, ICD formats, label coverage per month. *(user, confirmed)* |
| D37 | Next build session (S10) | When the user provides the features: fix the column map and graph schema v0.2 (nodes/edges mostly as v0.1), check fraud labels (present? where? label date? coverage?) and decide how to consume them, then DQ report and initial graph analysis. *(user, confirmed)* |

---

## 6. Assumptions in force (synthetic data only — verify on real data)

| # | Assumption | Verify with |
|---|---|---|
| A1 | `incurred_amount` = paid + outstanding reserve; 0 for repudiated/denied; ≤ claimed | Data owner |
| A2 | `policy_number` is on the claim table; if not, link to the member's policy active on `doa` | Data owner |
| A3 | `new_channel` ∈ {Agency, Channel Wise, Private Bank}; `sub_channel` Agency→Agency, Channel Wise→{Axis BB, HDFC BB}, Private Bank→Private Bank | User |
| A4 | Agency chain ZM → RM → AM → BM → SM (`current_rm_name`) → agent; `current_supervisor_*` kept as a property | Data owner |
| A5 | Real column names unknown; snake_case YAML names; `config/column_map.yaml` filled when real data arrives | User |
| A6 | Real id formats unknown; synthetic ids are made up (`P00012345`, `ROH000123`) | Data owner |
| A7 | Hospital and ICD fields sit on claim rows, not in master tables | Feature list |
| A8 | Annual policies (365 days); every claim inside its policy year | Data owner |
| A9 | `branch_name/code` filled only for Agency | Data owner |
| A10 | `agency_partner_code/name` filled for ~30% of Agency agents | Data owner |
| A11 | `si_bucket` labels like `"3-5L"` | Data owner |
| A12 | All indicators coded 0/1 | Data owner |
| A13 | `distribution_channel` = `new_channel`; `business_category` = `sub_channel` | User |
| A14 | `ped_flag` member-level 0/1; synthetic rule = `chronic_indicator`; real name to confirm | Data owner |
| A15 | Member age not emitted (not in the feature list) | Data owner |
| A16 | Fresh policies have a 30-day initial waiting period | User |
| A17 | Intimation lag: 20% 1–5 days before admission, 60% 0–2 days after, 20% 3–30 days after | Data owner |
| A18 | `procedure_description` = MEDICAL / SURGICAL MANAGEMENT placeholders | Data owner |
| A19 | Extension claim = same member, policy, hospital, ICD; child `doa` = previous `dod` + 0–15 days. Repudiated and denied both give incurred 0 | Data owner |
| A20 | `icd_chapter` = roman numeral; nested ICD blocks → innermost block | User |
| A21 | TPA, bank, product, plan, variant values are neutral labels (`TPA_01`, …) | — |
| A22 | Column names from the photos where shown (`finalclosuredate_date`, `policy_issue_date`, `zone`, `rohinicode`), else YAML names | User |
| A23 | Insight thresholds (90-day early claim, 90-day non-disclosure window, cost index ≥ 1.5, shrunk lift ≥ 3, LOS z ≥ 3, ≥ 4 extensions) are tunable choices | Claims SME |
| A24 | "65% accuracy" is probably **recall on fraud labels** → compare at the same number of flagged claims + precision + PR-AUC (`docs/07` §3.1) | Current model owner (T1) |

---

## 7. File map

| Need | File |
|---|---|
| Rules, decisions, assumptions | `00_BIBLE.md` |
| Last session, next step | `handover.md` (top entry) |
| Session roadmap, gates, next step | `sessions/session_plan.md` |
| In-session concerns, ideas, teaching notes | `sessions/decision_log.md` |
| Status, next blocks, all open questions | `progress_tracker.md` |
| Model build: signals, M2/M3/M4, batching, blocks R0–R6 | `docs/07_model_build_blueprint.md` |
| Stack, compliance, cluster_1 install, versions, licences, fallbacks | `docs/06_tech_requirements.md` |
| Where every field goes (node / edge / property) | `docs/02_graph_design.md` §3 |
| Metric definitions (early claim rate, lift, cost index) and 360 panels | `docs/03_insights_catalog.md` §2–3 |
| Machine-readable schema | `config/graph_schema_v0.yaml` (v0.1) |
| Cluster install files | `requirements/` (C file, C-lock, observed constraints, licence CSV) |
| Cluster checks | `notebooks/00a_cluster_diagnose.py`, `notebooks/00_env_check.py` |
| Run the synthetic pipeline (B1→B4 + PDF, with checks) | `python notebooks/run_all.py` |
| Synthetic sizes / thresholds / paths | `config/synthetic.yaml`, `config/insights.yaml`, `config/settings.yaml` |
| History, superseded docs, alternative install routes | `archive/` (index in `archive/README.md`) |
| Original feature photos | claude.ai project files `IMG_20261130_*.jpg` |

**Code layout**
```
config/     settings.yaml, synthetic.yaml, insights.yaml, graph_schema_v0.yaml
src/        common.py · generate/ (B1) · clean/ · graph/ · insights/ · export/ (HTML, PDF) · checks/ (only reader of _planted_truth.json)
notebooks/  00a_cluster_diagnose.py · 00_env_check.py · run_all.py (Databricks source format)
data/       synthetic/, reference/ (ICD master), processed/ — generated; real/ later (never shared)
outputs/    sanity/summary files, tables/, insights.json, demo_static.html, GNN_FWA_demo_report.pdf — generated
app/        Streamlit (optional, personal laptop)
```

---

## 8. Conventions

- Source tables: `policy_member_table` (policy × member), `sourcing_table` (one row per policy), `claim_table` (one row per claim incl. child claims).
- Dates ISO `YYYY-MM-DD`. Money INR (₹ lakh on screens). Names: strip + upper-case + collapse spaces before using as keys.
- Cost index needs ≥ 10 claims per cell; lift shrunk toward 1; early-claim rate always split by business type.

## 9. Mini glossary

| Term | Meaning |
|---|---|
| FWA | Fraud (intentional), Waste (over-use), Abuse (improper practice, grey zone) |
| Loss ratio | Σ incurred ÷ Σ premium (claimed loss ratio = Σ claimed ÷ Σ premium, secondary) |
| Early claim rate (ECR-k) | Share of claims with `doa − issue_date ≤ k` days |
| Lift | How much more often an agent's claims go to a hospital than the city norm |
| Cost index | Hospital's median claimed amount for an ICD block ÷ same-city median |
| As-of snapshot | Table computed from data up to a cut-off date only (no future leak) |
| LOS / PED / SI | Length of stay / pre-existing disease / sum insured |
| ROHINI | Registry of hospitals in the network of insurance (hospital id in India) |
| TPA | Third-party administrator |
| Extension / child claim | Follow-on claim for the same episode (id `<parent digits>/<n>`) |

## 10. Handover entry template

```
## Session N — DD Mon YYYY (block X: <title>)
### Done
### Decisions / changes (also in 00_BIBLE §5/§6)
### Open questions
### Next session starts with
```

## 11. Don'ts

- No Neo4j or any separate graph database / server (D29); no data outside the Databricks workspace.
- On the cluster: no torch from plain PyPI (CUDA build); no xgboost-cpu next to xgboost; no install without `-c cluster1-observed-constraints.txt`; no unpinned "latest" cluster libraries; nothing added without `docs/06` §9.
- Don't read `_planted_truth.json` outside `src/checks/`.
- Don't use `post_decision` fields as scoring inputs.
- Don't load JS from a CDN in the static HTML.
- Don't present synthetic numbers as real findings.
- Prefer small edits to docs; rewrite or merge files only when the user asks (done once on 1 Dec 2026).
