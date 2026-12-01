# 00 · PROJECT BIBLE — read this first, every session

Project: **GNN_FWA** — graph analytics (and later GNNs) for Fraud, Waste & Abuse in health insurance.
Owner: Risheek. Last updated: **1 Dec 2026 (Session 8, new direction after the manager meeting)**.

This file holds the rules for how we work, the decisions in force, and where to find things. If anything in `docs/01`–`05` or `config/graph_schema_v0.yaml` conflicts with §5 or §6 here, **this file wins** until those docs are updated.

---

## 1. What we are building right now

> **Direction change (1 Dec 2026, after the manager meeting):** the main goal is now a **supervised claim-level FWA classifier with reasons** on real data in Databricks, which must beat the current claims model (~65% "accuracy", metric to confirm). Hospital / agent identification is secondary; clustering and soft signals are welcome. Tech plan: `docs/06_tech_requirements.md`. Proposed decisions D28–D32 in §5.3. The demo description below is kept for history.

A **manager demo** that shows the scope and utility of connecting policy, sourcing-hierarchy and claim data into one graph. It runs on **synthetic data with our real column names** and shows label-free stories: hierarchy explorer, agent–hospital nexus, claim 360, hospital 360, data-quality flags.

Two deliverables:
1. **Static HTML** (single file, works offline) → for the meeting on the office laptop.
2. **Interactive Streamlit app** → built on the personal laptop.

The GNN is **roadmap only** in the demo (see `docs/04_modelling_path.md`).

---

## 2. Session ritual

**At the start of every session**
1. Read this file fully.
2. Read the **top entry** of `handover.md`.
3. Read `progress_tracker.md`: find the current block and its unchecked tasks.
4. Read that block in `session_plan.md`.
5. Open only the docs that block lists under **Read**. Don't reread everything.
6. Tell the user in 2–3 lines what this session will do. Ask if anything is unclear or conflicts.

**At the end of every session**
1. Tick the finished tasks in `progress_tracker.md`, set the block status, and add any new blockers or questions.
2. Add a new entry at the **top** of `handover.md` (template in §10).
3. If a decision changed, update §5 / §6 of this file. Keep decisions in one place.
4. Mirror `handover.md`, `progress_tracker.md` and (if changed) this file to the claude.ai project (`claude/` folder), so a chat without the desktop link can still pick up.

The local folder `C:\Users\rishe\GNN_FWA` is the **source of truth**. The claude.ai project holds mirrored copies.

---

## 3. How we work (rules)

1. **Simple first.** Build the smallest thing that tells the story, then extend. No frameworks, classes or abstractions the demo doesn't need.
2. **Don't hallucinate.** Never invent a column, business rule, code format or number and present it as real. If synthetic data needs a guess, mark it `[ASSUMPTION]` in the code comment **and** list it in §6.
3. **Ask when in doubt.** Prefer one short question over a silent guess, especially for business meaning.
4. **Explain concepts** when introducing them (metric, graph idea, library choice). The user wants to learn, not only receive code.
5. **One block at a time.** Finish the current block's "Done when" checks before starting the next.
6. **Done means:** runs end-to-end from a clean folder, checks pass, outputs saved, tracker updated.
7. **Planted ground truth** (`data/synthetic/_planted_truth.json`) is read **only** by validation checks. Insight, export and app code must never read it. Otherwise the demo "finds" what it was told.
8. **Leakage tag.** Fields tagged `post_decision` (repudiation/denial/last-action/closure dates, `incurred_amount`, claim status) are outcomes. They're fine for portfolio metrics (e.g. ICR) but never inputs to anything that scores a new claim.
9. Anomaly ≠ fraud. All outputs are worded as "review signals", never as accusations.

---

## 4. Environment and tools

| Where | What runs there | Constraints |
|---|---|---|
| **Office (Databricks notebook)** | Later: real data. Must be able to run generate → clean → graph → insights → static HTML, and the models | Own cluster (no ML runtime). Install only the pinned set in `requirements/` (`docs/06` §8). First run `notebooks/00_env_check.py`. **No Neo4j.** |
| **Office laptop** | Opens the meeting HTML | **Only HTML files** can be opened → single self-contained file, **no CDN / internet needed** |
| **Personal laptop** | Everything, plus the Streamlit app | — |

**Allowed libraries:** pandas, numpy, networkx, pyyaml, plotly, pyvis, faker (synthetic names), simple-icd-10 (ICD master; verified in B1), matplotlib + reportlab (PDF report, D25), streamlit (**personal laptop only**).

**Code rules**
- Core code (`src/`) must import and run inside a Databricks notebook: no Streamlit imports in `src/`, paths come from `config/settings.yaml`, no hard-coded Windows paths.
- Python ≥ 3.9 syntax (no `match`, no `X | Y` type hints).
- Fixed random seed (42) → the same data every run.
- Data files are CSV.
- Graph = `networkx.MultiDiGraph`. Node id = `"<Type>:<key>"` (e.g. `Policy:P00012345`). Node attr `ntype`, edge attr `etype`.
- Metrics and roll-ups use **pandas** (fast, simple). NetworkX is for traversal, ego-graphs, projections and visuals.

---

## 5. Decision log (in force)

### 5.1 Adopted from the Session 3 brainstorm (not objected to)
| # | Decision |
|---|---|
| D1 | Policy and Claim are **event nodes**; member, hospital, agent, sales person, branch, ICD, channel are entity nodes; measurements are properties |
| D2 | **One `SalesPerson` node type** with a `role` property and `REPORTS_TO` edges (any depth, any channel). **B6:** the agent is also a SalesPerson (role Agent, key `agent_code`); no Intermediary / Partner node types; any SalesPerson can sell (`SOURCED`: SalesPerson -> Policy) |
| D3 | **ICD as a tree**: chapter → block → level1 → level2 |
| D4 | Hospital key priority: `rohinicode` → `hospital_code` → normalised name + pincode |
| D5 | Low-cardinality categoricals (zone, SI bucket, product, TPA, bank name) stay properties |
| D6 | Every field has an `available_at` tag: `at_issuance` / `at_intimation` / `post_decision` / `derived` |
| D7 | The graph is a rebuildable view generated from the YAML config |
| D8 | Early-claim ratio at 30 / 90 / 180 days, always split by business type (fresh / renewal / port) |

### 5.2 Confirmed by the user on 30 Nov 2026 (Session 4)
| # | Topic | Decision |
|---|---|---|
| D9 | Scale | **~20k policies**. Other sizes scale from it; defaults in `config/synthetic.yaml` |
| D10 | Graph engine | **NetworkX**. Neo4j not used for the demo |
| D11 | Deliverables | Build the **interactive app** (personal laptop) **and** the **static HTML** for the meeting (office laptop) |
| D12 | Incurred amount | Claim data has **`incurred_amount`** → include it in synthetic data. Primary loss metric = **ICR = Σ incurred ÷ Σ premium**. Claimed loss ratio stays as a secondary metric. `incurred_amount` is tagged `post_decision` |
| D13 | Child / extension claim id | Parent `C1009882`; children `1009882/1`, `1009882/3` = `<parent digits>/<extension no>`. Parent has a `C` prefix, children don't. **Extension numbers can skip** (1, 3, …). Parent id = `"C" + part before "/"`. Needs cleaning on real data |
| D14 | Hierarchy names | ZM, RM, AM, BM are **person names** (no codes). `area_manager_code`, `current_rm_code`, `current_supervisor_code` exist per the feature list. `SalesPerson` key = **(role, normalised name)** |
| D15 | Name ambiguity | **Same name mapped to more than one boss = data-quality red flag.** In the graph it shows as a `SalesPerson` with more than one `REPORTS_TO` out-edge. The demo shows it on a data-quality panel. Production needs proper hierarchy-mapping ambiguity resolution |
| D16 | Feature list | The 7 photos in the claude.ai project are the feature list (summarised in `docs/02_graph_design.md` §3 and the YAML) |
| D17 | Claim → member | `member_id` is on the claim table → `Claim -FOR_MEMBER-> Member` is valid |
| D18 | Health indicators | Chronic / diabetes / hypertension / hyperlipidemia indicators are **member-level** → `Member` properties. Policy-level "any member" flags are derived |
| D19 | Hierarchy history | **Current mapping only** for the demo. Production fallback rule (documented, not built): if a person at any level is promoted or moves, their policies **and their subordinates** map to their boss; if the top-level boss changes, map each branch to the branch itself |
| D20 | agent_code vs advisor_code | Assume **different**. Agent SalesPerson key = `agent_code`; `advisor_code` kept as a property, not merged |
| D21 | "Target columns" | **Ignore for the demo.** The phrase came from the Copilot summary in the last photo ("premium, member and health columns, and the target columns"), not from us |
| D22 | ICD format | `icd_level2` = 4 characters, **no dot** (e.g. `K603`); `icd_level1` = 3 characters (`K60`); `icd_block` = range (`K55-K64`); plus chapter. Raw data has code + description mixed; the user will clean it. Synthetic data emits clean codes **plus** separate description columns |
| D23 | Bank-channel roles | From the feature list: `zonal_manager` and `branch_manager` are **Agency only**. In Axis BB / HDFC BB, `regional_manager` = RSM, `area_manager` = ASM, `current_rm_name` = SM |
| D24 | Planted scenarios | The four in `docs/01_scope_and_demo.md` §4 (agent–hospital nexus, expensive hospital, possible non-disclosure, extension chain) **plus** a small hierarchy-name-ambiguity case (D15) |
| D25 | PDF report | User asked (30 Nov 2026) for a **simple manager PDF built last**, from tested outputs only. It leaves out the agent–hospital nexus / ring-style story (that stays in the HTML). Built with matplotlib + reportlab (`src/export/build_pdf.py`) |
| D26 | Insights | Kept **simple and explainable**: thresholds in `config/insights.yaml`; six rule-based review signals, signal score = count; lift shrunk toward 1; cost index only on cells with ≥ 10 claims; flags use no `post_decision` field |
| D27 | B6 wording (1 Dec 2026) | Firm terms: **Loss ratio** (not ICR; = incurred / written premium), **Early claim rate** (not ECR), **New business** (= fresh; port shown as **Port/rollover**, separate), **Number of claims** (one per hospital stay; extensions noted separately). Early-claim signal uses **90 days**. HTML demo = 5 tabs (treemap, data quality, how it grows, roadmap removed); PDF p5 = roadmap + asks only. Full list: `docs/b6_change_log.md` |


### 5.3 Proposed in Session 8 (1 Dec 2026) — pending user confirmation
| # | Topic | Decision |
|---|---|---|
| D28 | Goal | Supervised claim-level fraud classification with per-claim reasons; beat the current ~65% model on the **same test claims and metric** (T1). Hospital/agent scoring = roll-up of claim scores unless node labels exist (T9) |
| D29 | Graph store | **No graph database.** Graph = node/edge **Delta tables in Unity Catalog**, loaded in memory as PyG `HeteroData` / NetworkX / GraphFrames. All data stays in the Databricks workspace (IRDAI localisation, no new servers) |
| D30 | Stack | **Our own cluster, no ML runtime assumed.** Baseline Databricks Runtime **18 LTS** (Spark 4.1.0, Python 3.12.3), CPU, **dedicated** access mode. Every library pinned in `requirements/requirements-gnnfwa.txt`, installed with `-c requirements/runtime-dbr18lts-constraints.txt` (never change runtime packages). Key pins: torch 2.9.0+cpu, torch_geometric 2.8.1, pyg_lib 0.7.0+pt29cpu (**required**, not on PyPI), captum 0.9.0, lightgbm 4.6.0, **xgboost-cpu** 3.1.1, shap 0.49.1, networkx 3.4.2, GraphFrames 0.12.3 (Maven + graphframes-py), mlflow-skinny 3.8.1. Tested 11/11 in a replica (`docs/06` §9). Avoid GPL (igraph, leidenalg), DGL, PyGOD |
| D31 | Model ladder | M0 rebuild current model → M1 GBDT → M2 GBDT + time-correct graph features → M3 hetero GNN (PyG, CPU) → M4 hybrid. GNN must beat M2 |
| D32 | Reasons & eval | Reasons = SHAP top features as fixed templates + graph evidence + Captum attributions for the GNN; stored with score and model version. Time-based split; graph/label features computed only from claims decided before the scoring date; PR-AUC + precision/recall at investigator capacity |

---

## 6. Assumptions in force (synthetic data only — verify on real data)

| # | Assumption | Why we need it | Verify with |
|---|---|---|---|
| A1 | `incurred_amount` = paid + outstanding reserve; **0** for repudiated/denied claims; ≤ claimed amount | To generate realistic values | Data owner |
| A2 | `policy_number` is also on the claim table (Q1 confirmed only `member_id`). If not, link the claim to the member's policy active on `doa` | Claim → Policy edge | Data owner |
| A3 | Channel values: `new_channel` ∈ {Agency, Channel Wise, Private Bank}; `sub_channel` Agency→Agency, Channel Wise→{Axis BB, HDFC BB}, Private Bank→Private Bank | Values seen in the photos; the parent–child mapping is our guess | User |
| A4 | Agency chain: ZM → RM → AM → BM → SM (`current_rm_name`) → agent. `current_supervisor_name/code` kept as an **Intermediary property** in v0 (its place in the chain is unknown) | Build the hierarchy | Data owner |
| A5 | Real column names are unknown; we use the snake_case names in the YAML. A `config/column_map.yaml` (synthetic → real) will be filled when real data arrives | Swap in real data by renaming | User |
| A6 | Real ROHINI / policy / member / agent id formats are unknown; synthetic ids use obvious made-up formats (e.g. `P00012345`, `ROH000123`) | Readable demo | Data owner |
| A7 | Hospital and ICD fields sit on the claim rows (as in the feature list), not in separate master tables | Realistic cleaning | Feature list |
| A8 | Annual policies (365-day term); every claim falls inside its policy year | Claim timing | Data owner |
| A9 | `branch_name` / `branch_code` are filled **only for Agency** (BM is Agency-only, D23); blank for bank channels | Hierarchy build | Data owner |
| A10 | `agency_partner_code/name` are filled for ~30% of Agency agents only | Partner nodes | Data owner |
| A11 | `si_bucket` labels look like `"3-5L"`; real label format unknown | Readable buckets | Data owner |
| A12 | All indicators (health, PA rider, auto-debit) are coded **0/1** | Simple flags | Data owner |
| A13 | `distribution_channel` = `new_channel` and `business_category` = `sub_channel` (real values unknown) | Fill the columns | User |
| A14 | **`ped_flag`** is member-level 0/1 (replaces policy-level `n_ped_members`, B6); synthetic rule: = `chronic_indicator`. Real column name to confirm | Consistency | Data owner |
| A15 | **Member age is not emitted** (not in the feature list); it only drives `patient_age` and premiums. If real data has a member age/DOB column, add it | Avoid inventing a column | Data owner |
| A16 | Fresh policies have a 30-day initial waiting period: background data has no non-injury admissions in the first 30 days of a fresh policy | Realistic early-claim baseline | User |
| A17 | Intimation lag: 20% intimated 1–5 days *before* admission (planned), 60% within 0–2 days, 20% 3–30 days after | Realistic dates | Data owner |
| A18 | `procedure_description` = `MEDICAL MANAGEMENT` / `SURGICAL MANAGEMENT` (real free text unknown) | Placeholder text | Data owner |
| A19 | Extension (child) claim = follow-on claim for the same episode: same member, policy, hospital and ICD; child `doa` = previous `dod` + 0–15 days. Repudiated vs denied: both give incurred = 0 (exact business difference not confirmed) | Child-claim realism | Data owner |
| A20 | `icd_chapter` = roman numeral (`XI`); when ICD blocks are nested (e.g. `C50-C50` inside `C00-C75`) `icd_block` = the **innermost** block | ICD tree | User (Q7) |
| A21 | TPA, bank, product, plan and variant values are neutral labels (`TPA_01`, `BANK_04`, `PRODUCT_A`) | Don't fake real names | — |
| A22 | Column names: taken from the feature photos where they show snake_case (e.g. `finalclosuredate_date`, `policy_issue_date`, `zone`, `rohinicode`); otherwise the YAML snake_case names (A5) | Real names where known | User |
| A24 | The current model's "65% accuracy" is probably **recall on fraud labels** (user's guess, 1 Dec 2026). Compare models on recall at the **same number of flagged claims** + precision + PR-AUC (`docs/07` §3.1) | Fair baseline comparison | Current model owner (T1) |
| A23 | Insight thresholds (60-day early claim, 90-day non-disclosure window, cost index ≥ 1.5, shrunk lift ≥ 3, LOS z ≥ 3, ≥ 4 extensions) are tunable choices, not business rules | Simple review signals | Claims/investigation SME |

---

## 7. File map — where to look for what

| Need | File |
|---|---|
| Rules, decisions, assumptions | `00_BIBLE.md` (this file) |
| What happened last time, next steps | `handover.md` (top entry) |
| What each build block does, and its "Done when" | `session_plan.md` |
| What's done / open / blocked | `progress_tracker.md` |
| Demo storyline, planted scenarios, roadmap, asks | `docs/01_scope_and_demo.md` (§4, §6, §7) |
| Where every field goes (node / edge / property) | `docs/02_graph_design.md` §3 |
| Metric definitions (ECR, lift, cost index, …) | `docs/03_insights_catalog.md` §2 |
| Insight panels per screen | `docs/03_insights_catalog.md` §3 |
| GNN roadmap and why | `docs/04_modelling_path.md` |
| Signals → insights/features/reasons; M2/M3/M4 build, batching, training setup; build blocks R0–R6 | `docs/07_model_build_blueprint.md` |
| Tech requirements v1: pinned versions, licences, install routes, future experiments, fallbacks | `docs/06_tech_requirements.md` + `requirements/` |
| Cluster environment check (11 PASS/FAIL checks) | `notebooks/00_env_check.py` |
| Industry and literature context | `docs/05_literature_and_industry.md`, `plan.md` |
| Machine-readable schema | `config/graph_schema_v0.yaml` (→ v0.1 in B2) |
| Synthetic sizes and scenario parameters | `config/synthetic.yaml` (B1; also holds the ICD code list) |
| Paths, seed | `config/settings.yaml` (created in B1) |
| Regenerate synthetic data | `python -m src.generate.make_data` then `python -m src.checks.check_b1_data` (run from the project root) |
| B1 sanity numbers (ICR, ECR, planted stats) | `outputs/b1_sanity.txt` |
| Run everything (B1→B4 + PDF, with checks) | `python notebooks/run_all.py` (also a Databricks notebook) |
| Graph summary / insight stories / validation | `outputs/b2_graph_summary.txt`, `outputs/b3_stories.md`, `outputs/b3_validation.txt` |
| Insight thresholds | `config/insights.yaml` |
| Meeting deliverables | `outputs/demo_static.html` (offline), `outputs/GNN_FWA_demo_report.pdf` |
| Original feature photos | claude.ai project files `IMG_20261130_*.jpg` |

**Code layout** (✅ = built)
```
config/            settings.yaml ✅, synthetic.yaml ✅, graph_schema_v0.yaml, column_map.yaml (later)
data/synthetic/    policy_member_table.csv, sourcing_table.csv, claim_table.csv, _planted_truth.json  ✅ (generated)
data/reference/    icd_master.csv ✅ (generated from simple-icd-10)
data/real/         real extracts later (never committed / shared)
data/processed/    cleaned tables from src/clean/pipeline.py ✅ (policies, members, claims, sales_people, hierarchy, hospitals, icd_*)
src/common.py      project root, YAML loading, paths ✅
src/generate/      ✅ make_data.py (entry) · icd_master · hierarchy · policies · hospitals · claims · scenarios · sanity
src/clean/         ✅ claim_id · text · hospital (key + ROHINI resolution) · icd · pipeline (entry)
src/graph/         ✅ build (entry, YAML-driven) · projections (AGENT_HOSPITAL) · queries (ego-graph, sourcing chain, ambiguities)
src/insights/      ✅ metrics · hierarchy · peers (lift, cost index) · flags · cards · run (entry)
src/export/        ✅ build_static_html · build_pdf
src/checks/        validation (the only code allowed to read _planted_truth.json) · check_b1_data ✅ · check_b2 ✅ · validate_planted ✅
app/               Streamlit app (personal laptop only)
notebooks/         run_all.py ✅ (Databricks source format; runs B1→B4 + PDF)
outputs/           ✅ b1_sanity.txt, b2_graph_summary.txt, graph.pkl, tables/*.csv, insights.json, b3_*.md/txt, demo_static.html, GNN_FWA_demo_report.pdf
requirements.txt   ✅ (faker and simple-icd-10 pinned for identical output)
```

---

## 8. Conventions

- **Source tables (synthetic = real names):** `policy_member_table` (one row per policy × member), `sourcing_table` (one row per policy), `claim_table` (one row per claim, incl. child claims).
- **Dates:** ISO `YYYY-MM-DD`. Synthetic window: policies issued Jan 2024 – Jun 2026; claims up to Oct 2026.
- **Money:** INR. Show ₹ lakh in screens.
- **Names:** normalise with strip + upper-case + collapse spaces before using as keys.
- **Metric rules** (from `docs/03` §2): cost index needs ≥ 10 claims per cell; lift is shrunk toward 1 for small counts; ECR always split by business type.

---

## 9. Mini glossary

| Term | Meaning |
|---|---|
| FWA | Fraud (intentional), Waste (over-use), Abuse (improper practice, grey zone) |
| ICR | Incurred claims ratio = Σ incurred ÷ Σ premium |
| Claimed loss ratio | Σ claimed ÷ Σ premium (secondary) |
| ECR-k | Early-claim ratio: share of claims with `doa − issue_date ≤ k` days |
| Lift | How much more often an agent's claims go to a hospital than the city norm |
| Cost index | Hospital's median claimed amount for an ICD block ÷ same-city median |
| LOS | Length of stay = `dod − doa` |
| PED | Pre-existing disease |
| SI | Sum insured |
| ROHINI | Registry of hospitals in the network of insurance (standard hospital id in India) |
| TPA | Third-party administrator |
| Extension / child claim | Follow-on claim for the same episode (id `<parent digits>/<n>`) |
| Ego-graph | Everything within k hops of one node |

---

## 10. Handover entry template

```
## Session N — DD Mon YYYY (block Bx: <title>)
### Done
- …
### Decisions / changes (also copied to 00_BIBLE §5/§6)
- …
### Problems / open questions
- …
### Next session starts with
- Block Bx, task y. First command to run: …
```

---

## 11. Don'ts

- Don't add Neo4j, PyTorch, PyG or a database for the demo.
- On the cluster: don't `pip install torch` without the CPU index, don't install plain `xgboost` (pulls an NVIDIA proprietary package; use `xgboost-cpu`), don't install without the runtime constraints file, don't add a library without the `docs/06` §10 checklist.
- Don't read `_planted_truth.json` outside `src/checks/`.
- Don't use `post_decision` fields as scoring inputs.
- Don't load JS from a CDN in the static HTML.
- Don't present synthetic numbers as real findings. Every screen footer says "synthetic data".
- Don't rewrite docs wholesale. Make small edits and note them in the handover.
