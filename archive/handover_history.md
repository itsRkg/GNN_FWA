# Handover history (archived)

Older session entries moved out of `handover.md` to keep it short (bible §2). Newest first. Paths inside these entries are as they were at the time; superseded docs now live in `archive/`.

---
## Session 9 — 1 Dec 2026, night (teaching: graph data model; session mode)

### Done
- New working mode (D33): step-by-step sessions; `sessions/decision_log.md` (in-session log) and `sessions/session_plan.md` (roadmap, gates) created; bible §2 ritual + §5.4 + file map updated.
- Taught: nodes / attributes / edges / storage / how we analyse the tables, with real rows from `data/processed/` and claim `C4476912`; negative-lag check run on synthetic data (20.4%, planted by A17, not a finding).

### Decisions / changes (also in 00_BIBLE §5.4)
- D33 session mode · D34 data before model · D35 feature cards (proposed) · D36 DQ checks mandatory · D37 S10 scope.

### Open questions
- Q13 (policy_number / member_id / parent id on claim table?), Q14 (first-inception date?), T5 (scoring time → is LOS usable?). S9-C1 360 features still to be discussed.

### Next session starts with
- S9 part B (360 features → feature cards) if not finished; then **S10** when the user brings the final feature list.

---
## Session 8 (cont., 1 Dec 2026, evening) — files consolidated; GraphFrames re-tested

### Done
- User asked to remove redundancy and update everything to the latest decisions without blowing future context. Did it without deleting anything: superseded files moved to `archive/` (index `archive/README.md`).
- Rewrote `00_BIBLE.md` (current goal first, decisions D1–D32 and assumptions A1–A24 kept, file map for the new layout, ritual: keep 3 handover entries, mirror to project `GNN_FWA/<path>`).
- `progress_tracker.md` now holds everything open: Next, blocks B (done) + C0/R0–R6, all questions (T1–T14, Q2–Q12). `session_plan.md` archived (B blocks done).
- `docs/06` → **v2.0**, cluster_1 only (route C + GraphFrames, steps, SHA-256 for wheels and the 4 JARs, component register with versions on cluster_1, licences, F1–F14, change control, blockers). v1.3 with routes A/B, stock 17.3 ML and the 18 LTS plan → `archive/docs/`.
- Re-ran `00_env_check` on the route C replica with the final profile (graphframes 0.12.3 expected): **11/11 PASS**, GraphFrames on Spark 4.0.0 resolved exactly 4 JARs (graphframes-spark4, graphframes-graphx-spark4 0.12.3, datasketches-java 6.2.0, datasketches-memory 3.0.2). Licence CSV regenerated for route C (39 added, all permissive). `-C-lock.txt` now includes graphframes-py.
- Archived: `plan.md` (label-free research plan), `session_plan.md`, `docs/01`, `docs/04`, `docs/05`, `docs/b6_change_log.md`, `docs/md_visuliser.ipynb` (pasted copies of the docs), requirements for routes A/B, 17.3 ML and 18 LTS. `src/export/build_pdf.py` now reads `archive/docs/01_scope_and_demo.md`.

### Decisions / changes
- GraphFrames 0.12.3 (graphframes-py + JAR) is **required** on cluster_1 (D30 updated). Open questions renumbered in the tracker: T12 nccl licence, T13 "no open source" meaning, T14 confirm D28–D32.

### Next session starts with
- Unchanged: after the platform team installs route C + GraphFrames, run `00a_cluster_diagnose.py`, `00_env_check.py` (profile `cluster1-C`), `run_all.py` on cluster_1; then R0.

---
## Session 8 (cont., 1 Dec 2026, 18:14) — GraphFrames is REQUIRED on cluster_1 (not conditional)

- User confirmed cluster_1 has **no** GraphFrames installed. Changed from "conditional" to **required**.
- Versions: Python `graphframes-py==0.12.3` (PyPI, pure-Python, no required deps, Apache-2.0, sha256 `ecf4ab9a…0f48`) + Maven JAR `io.graphframes:graphframes-spark4_2.13:0.12.3` (latest release on Maven Central, checked today). Exclude `org.scala-lang:scala-library` in the Maven install. Transitive JARs: graphframes-graphx-spark4_2.13 0.12.3, datasketches-java 6.2.0, datasketches-memory 3.0.2.
- Updated: `requirements/requirements-gnnfwa-cluster1-C.txt` (adds graphframes-py + JAR notes), `docs/06` §5.0b/§5.0c rows (v1.3 numbering; now `docs/06` v2.0 §5), `notebooks/00_env_check.py` profile cluster1-C now expects graphframes 0.12.3.
- Needs dedicated access mode + `spark.sparkContext.setCheckpointDir(<volume path>)` for connected components.
- Next: unchanged — after install run 00a_cluster_diagnose, 00_env_check (cluster1-C), run_all; then R0.

---
## Session 8 (cont., 1 Dec 2026, 17:51) — checked the install request for cluster_1 → route C (torch 2.14.0+cpu)

### Done
- User shared a draft install request (Copilot, signed Naveen Kumar): torch 2.15.0+cpu from download.pytorch.org; torch_geometric 2.8.1; pyg_lib "built for torch 2.15.0+cpu"; captum 0.9.0; xgboost-cpu 3.1.1; graphframes-py 0.12.3 + JAR io.graphframes:graphframes-spark4_2.13:0.12.3; simple-icd-10 2.1.1; pyvis 0.3.2; reportlab 4.5.1. Notes: cluster can't reach download.pytorch.org / data.pyg.org → wheels go to `/Volumes/abhi_bi_platform_prod/ga/vol_analytics/Risheek/wheels/libs/`; don't change MLflow or any installed library.
- Re-checked live: torch 2.15.0+cpu exists on the PyTorch CPU index, but PyG still has **no pyg_lib for torch 2.15** (newest CPU page torch-2.14.0; pyg_lib 0.9.0+pt214cpu, abi3 wheel).
- Tested on replicas of the cluster's observed versions: (a) torch 2.15.0+cpu + PyG without pyg_lib → `NeighborLoader` ImportError; (b) xgboost-cpu 3.1.1 next to xgboost 3.0.0 silently overwrites the `xgboost` module (import = 3.1.1, pip lists both, `pip check` blind), and uninstalling either deletes xgboost; (c) **route C** = torch 2.14.0+cpu + pyg_lib 0.9.0+pt214cpu + torch_geometric 2.8.1 + captum 0.9.0 + pyvis + reportlab + simple-icd-10: only additions (38 pkgs), `pip check` clean, `00_env_check` 11/11 (new profile `cluster1-C`, auto-selected), `run_all.py` 29/29, 16/16, 6/6 + HTML + PDF; installs as written from a local wheel folder (volume stand-in).
- Wheels for the volume with SHA-256 (in `requirements-gnnfwa-cluster1-C.txt` and `docs/06` §5.0c). `docs/06` → v1.3 §5.0c (now archived; current = v2.0 §5). Synced the 16:03 files that hadn't reached the repo.

### Decisions / changes
- **Recommended for cluster_1: route C (torch 2.14.0+cpu).** Route B (2.9.0+cpu) stays as tested fallback. xgboost-cpu removed from the request (keep xgboost 3.0.0; swap to xgboost-cpu==3.0.0 only after uninstalling xgboost + nccl, if compliance asks). GraphFrames 0.12.3 only if `00a_cluster_diagnose` shows no bundled GraphFrames.

### Next session starts with
- After the platform team installs route C: run `notebooks/00a_cluster_diagnose.py`, `notebooks/00_env_check.py` (expects profile `cluster1-C`), `notebooks/run_all.py`; bring the tables.

---

## Session 8 (cont., 1 Dec 2026, 16:03) — actual installed packages on cluster_1: verdict + route A/B

### Done
- Screenshots of cluster_1 (Python 3.12.3, Spark 4.0.0): torch 2.15.0 CUDA as a cluster library fails on import (`libtorch_cuda.so: undefined symbol: ncclCommResume`). Observed different-but-OK versions: optuna 4.7.0, pyarrow 19.0.1, scipy 1.15.1, mlflow-skinny 3.0.1, xgboost 3.0.0, shap 0.54.1, setuptools 84.2.1, networkx 3.7. Missing: torch_geometric, pyg_lib, captum, pyvis, reportlab, simple-icd-10.
- Rebuilt the observed set (`requirements/cluster1-observed-constraints.txt`); routes A (torch 2.7.0+cpu) and B (torch 2.9.0+cpu) both: only additions, 11/11, run_all passes. xgboost 3.0.0 brings `nvidia-nccl-cu12` (proprietary); xgboost-cpu==3.0.0 tested drop-in.
- New `notebooks/00a_cluster_diagnose.py`; env_check auto-profile; `docs/06` v1.2 §5.0b; `package_licences_cluster1.csv`. (Desktop link dropped then; synced at 17:51.)

---

## Session 8 (cont., 1 Dec 2026, 15:47) — our real cluster is Runtime 17.3 (ML); minimal add-on set

### Done
- User shared a photo of the cluster picker: `abhi-prod-analytics-cluster_1` = 17.3 · Spark 4.0.0 · Scala 2.13, driver Standard_E8as_v4 64 GB/8 cores, 2 workers (128 GB/16 cores); also `abhi-prod-analytics-large-cluster` = 17.3 LTS ML. The notebook output shows someone ran `pip install torch==2.5.1` + captum → CUDA torch + nvidia-*-cu12 + triton and an "incompatible" warning.
- Fetched 17.3 LTS and 17.3 LTS ML release notes. ML has torch 2.7.0+cpu, LightGBM 4.6.0, XGBoost 3.0.0, SHAP 0.47.1, NetworkX 3.4.2, optuna, imbalanced-learn, mlflow-skinny 3.0.1, bundled GraphFrames 0.8.4-db1; standard 17.3 has none of the ML libraries.
- Minimal add-on for 17.3 LTS ML = 7 packages (`requirements/requirements-gnnfwa-dbr17.3ml.txt`), pyg_lib 0.5.0+pt27cpu (newest for torch 2.7). Replica test: only additions (33 pkgs, 20 MB offline, all permissive), nothing of the runtime changed, `pip check` clean, `00_env_check` (new profile `dbr17.3-lts-ml`) 11/11, `run_all.py` 29/29, 16/16, 6/6 + HTML + PDF.
- GraphFrames: bundled db1 build not downloadable; public 0.10.1 and 0.12.3 both PASS on Spark 4.0.0. graphframes-py 0.10.1 pins nose (LGPL); 0.12.3 doesn't → fallback = 0.12.3.
- `00_env_check.py` now has version profiles (`dbr17.3-lts-ml` default, `dbr18-lts`) and prints the runtime version. `docs/06` → v1.1 with §5.0. Bible D30 updated.

### Problems / open questions
- Confirm cluster_1 is the ML runtime (first lines of `00_env_check`).
- Clean up the torch 2.5.1 CUDA install (detach/re-attach notebook if %pip; remove the cluster library + restart if installed on the cluster).
- Bundled GraphFrames 0.8.4-db1 on Spark 4.0 must be proven by check 11 on the cluster.

### Next session starts with
- On cluster_1: install per `docs/06` §5.0, run `notebooks/00_env_check.py` (profile `dbr17.3-lts-ml`), then `notebooks/run_all.py`. Bring the output table.

---

## Session 8 (cont., 1 Dec 2026, afternoon) — docs/06 v1: verified, tested tech requirements

### Done
- User: we use **our own Databricks cluster** (install libraries ourselves) → no ML runtime assumed. Wants exact versions, which models use what, future experiments covered, no hallucination, no tech blockers later.
- Verified from official pages: latest LTS = **Runtime 18 LTS** (Spark 4.1.0, Python 3.12.3, EoS 10 Jun 2029); **19 is not LTS** (v0 was wrong to cite 19). Pulled 18 LTS preinstalled package versions and 18 LTS ML bundled versions.
- Built a replica (Python 3.12.3 + runtime package versions + our pins + local Spark 4.1.0/Java 21): **`notebooks/00_env_check.py` 11/11 PASS**; existing `run_all.py` B1 29/29, B2 16/16, B3 6/6, HTML + PDF, no warnings; offline wheel-bundle install (117 wheels, 453 MB) works.
- Findings fixed: plain `xgboost` pulls `nvidia-nccl-cu12` (NVIDIA proprietary) → **xgboost-cpu**; `pyg-lib` is **not on PyPI** and NeighborLoader fails without it (full-batch fallback works); reportlab 5.x needs pillow ≥ 13 (runtime has 11.1.0) → reportlab 4.5.1; Captum needs `return_type='probs'`; `to_hetero` needs the forward arg named `edge_index`; hetero explainer needs ≥ 2 layers; MLflow logs torch without `+cpu` → pass `pip_requirements`; standard access mode = Maven allowlist + no SparkContext → **dedicated** mode.
- Wrote **`docs/06_tech_requirements.md` v1.0** (component register with versions/licences/sources/used-by, consumption matrix, future-experiment register F1–F14, install routes, checksums, change control, blockers B1–B14) + `requirements/` (requirements, runtime constraints, full lock, licence CSV) + `notebooks/00_env_check.py`. Bible D30 + §4 + don'ts updated; `requirements.txt` header points to the pinned set.

### Problems / open questions
- New **T10** (runtime version + access mode of our cluster) and **T11** (which of PyPI / download.pytorch.org / data.pyg.org / Maven Central the cluster can reach).
- Not yet run on Databricks itself → first task of R0: run `00_env_check` and `run_all.py` on the cluster.
- A fetched Databricks release-notes page summary contained an odd "security advisory" pointing to a non-Databricks domain; ignored, flagged to the user.

### Next session starts with
- User checks compliance (`requirements/package_licences.csv`, `docs/06` §3/§13) and answers T10/T11 (+ T1–T9). Then R0: install per `docs/06` §8, run `notebooks/00_env_check.py`, then `notebooks/run_all.py`.

---

## Session 8 — 1 Dec 2026 (new direction: tech requirements for the supervised claim model)

### Done
- Read bible, Session 7 handover, `docs/02`, `docs/04`, `plan.md`.
- User's meeting pointers: build **claim-side FWA classification with reasons** (beat the current ~65% claims model); hospital / agent fraud identification as a bonus; clustering and soft signals welcome. Fraud target per claim expected to exist.
- Researched the compliant stack (Databricks Runtime 19 ML contents, GraphFrames revival, PyG CPU install + explain/Captum, DGL slowdown, Kuzu archived, Neo4j licensing, Neo4j Virtual Graph / PuppyGraph, IRDAI records localisation, ICS 2023, Fraud Monitoring Framework 2025, DPDP Rules 2025).
- Wrote **`docs/06_tech_requirements.md`**: questions T1–T9, constraints C1–C6, graph-store options table (decision: Delta node/edge tables, no graph DB), stack with licences, architecture, model ladder M0–M4, three-layer reasons, time-correct evaluation, rough sizing, IT/InfoSec asks, risks.
- Bible: §1 direction note, §5.3 proposed decisions **D28–D32**, file-map row.
- Follow-up in the same session: wrote **`docs/07_model_build_blueprint.md`**. It covers: compute once / use three times (360s + peer comparisons → insight screens, model features and reason evidence); signal catalogue (claim, hospital and agent 360, graph/soft signals); as-of rules (monthly snapshots with a one-month lag, label-known date, leave-one-out, shrinkage); common training setup; M2 (LightGBM + snapshot features + SHAP); M3 (hetero GNN, entity nodes static, claim nodes carry the M2 row, shortcut claim–agent edge, temporal NeighborLoader); M4 (score blend first, then out-of-time GNN embeddings); proposed build blocks R0–R6.
- User thinks the 65% figure is **recall on fraud labels** → compare at the **same alert volume** (bible A24).

### Decisions / changes
- Proposed D28–D32 (bible §5.3) — **pending user confirmation**.
- The `docs/06_demo_script.md` idea from Session 7 is dropped (demo is done); number 06 is now the tech requirements.

### Problems / open questions
- **T1** what "65% accuracy" measures; **T2/T3** label source and whether only investigated claims are labelled; T4–T9 in `docs/06` §2.
- Exact meaning of the company's "no open source" rule (server vs licence) — affects what else is blocked.
- Pip approval for `torch_geometric`, `captum`.

### Next session starts with
- User reviews `docs/06`, confirms D28–D32 and brings answers to T1–T9. Then plan blocks for M0/M1 on real data (column map, label join, time split). First command: none (planning).

---

## Session 7 — 1 Dec 2026 (block B6: review + wording changes)

### Done
- Walked the user through the HTML page by page (+ matching PDF sections), explaining every term. All changes logged in **`docs/b6_change_log.md`** (#1-#17, #9 cancelled) and applied at the end.
- Wording: Loss ratio (not ICR), Early claim rate (not ECR), New business / Port/rollover / Renewal labels, Number of claims (+ extensions noted), Claims / LR, exact-rule column on signals, lift table headers in plain English + one marked illustration row (5/5 claims -> raw lift 20x, adjusted 4.8).
- Model: `ped_flag` member-level (replaces `n_ped_members`); no Intermediary / Partner nodes - agent = SalesPerson role Agent, any SalesPerson can source a policy (SalesPerson 1,149, REPORTS_TO 1,139); siblings' median now excludes self (>= 2 peers); early-claim signal 60 -> 90 days (review queue 823 -> 1,129 incl. agent signal; 1,125 for the PDF's 5 signals).
- HTML: 5 tabs (Problem, Graph, Agent story, Claim 360, Hospital 360); treemap, data quality, how it grows, roadmap removed; sub-channel table moved to tab 1; floating graph pictures now re-fit when their tab opens. PDF: p5 = roadmap + asks only; data-quality takeaway removed.
- Clean-folder rebuild: 29/29, 16/16, 6/6; HTML offline test 0 external requests / 0 JS errors; PDF 5 pages with no nexus/ring/ICR/ECR/fresh/episode wording.

### Problems / open questions
- Open the HTML in Edge and on the office laptop before the meeting. New Q11 (direct sales by managers), Q12 (real PED column name).
- Parked for later: "Sales team watch-list" table (any level vs peers), optional Hospital -> ICD block derived edge.

### Next session starts with
- B6 remaining: timed dry run (`docs/06_demo_script.md`), office-laptop test. First command: `python notebooks/run_all.py`.

---

## Session 6 — 30 Nov 2026 (blocks B2, B3, B4 + manager PDF)

### Done
- **B2** clean + graph: `src/clean/` (claim_id, text, hospital, icd, pipeline → `data/processed/*.csv`), YAML → **v0.1** (`config/graph_schema_v0.yaml`, generic node/edge specs + per-channel role chains), `src/graph/` (build, projections, queries). `python -m src.checks.check_b2` → **16/16**. 73,638 nodes / 102,126 edges in ~4 s. Hospital key: 85.5% ROHINI on row, +1,060 rows linked via code/name, 27 rows unlinkable → 23 extra hospital records (realistic DQ story). Doc edits: `docs/01` §8 note, `docs/02` §3.1 indicators → Member.
- **B3** insights (kept simple, D26): `src/insights/` (metrics, hierarchy roll-up + sibling median, peers: shrunk lift + cost index, six flags, cards, run). `python -m src.insights.run` → 13 tables, `outputs/insights.json`, `outputs/b3_stories.md`. `python -m src.checks.validate_planted` → **6/6**, all 5 planted stories found at rank 1 / 100%, and no insight/export code mentions the truth file.
- **B4** `outputs/demo_static.html` (7 MB, 9 sections, tabs). Headless Chrome with the network **off**: every section renders, treemap 1,156 boxes, both pyvis graphs draw, **0 external requests, 0 JS errors**. pyvis' Bootstrap CDN links are stripped, and the build fails if any external link remains. `notebooks/run_all.py` (Databricks format) runs B1→B4+PDF from a **clean folder in ~20 s**.
- **PDF** (D25): `outputs/GNN_FWA_demo_report.pdf`, 5 pages: summary, early claims + channels, hospital cost comparison, five review signals + example claim + extension chain, data quality, how it grows, roadmap, asks. **No agent–hospital nexus / ring content** (agent flag excluded from counts; "ring detection" wording removed from the roadmap). Built last; checked by rendering every page.

### Key numbers (from outputs)
- ICR 74.9% · ECR-90 fresh 21.2% / renewal 25.8% / port 26.7% · 819 of 7,506 claims (10.9%) trip ≥ 1 of the 5 PDF signals (823 with the agent signal).
- Featured (picked from outputs, not the truth file): agent AG662930 lift 8.1× at BEDI HOSPITAL (HTML only); CHAR MEMORIAL HOSPITAL Mumbai K80-K87 cost index 2.00×; 35 non-disclosure flags (30 planted + 5 background at 46–90 days).

### Decisions / changes (also in 00_BIBLE)
- D25 PDF (simple, built last, no nexus/ring); D26 simple insights with thresholds in `config/insights.yaml`; A23 thresholds are tunable choices.
- Bank roles in the hierarchy: Axis/HDFC BB = RSM/ASM/SM; Private Bank = RM/AM/SM (photo shows no RSM label for Private Bank).
- Settings: `source: synthetic|real`; new paths `data/processed`; output file names in `settings.yaml`.

### Problems / open questions
- The user should open `demo_static.html` in **Edge** and on the **office laptop** (only Chrome was tested, headless).
- An extension-chain example escalates to Rs 21 lakh (synthetic escalation compounds); fine for the method, but say "synthetic" if asked.
- Q1 (demo date) and Q8–Q10 still open.

### Next session starts with
- B6 rehearsal: `docs/06_demo_script.md` from `outputs/b3_stories.md`. First command: `python notebooks/run_all.py` to regenerate everything, then open `outputs/demo_static.html`. B5 (Streamlit) only if time allows.

---

## Session 5 — 30 Nov 2026 (block B1: synthetic data generator)

### Done
- Read bible, Session 4 handover, B1 plan, `docs/01` §4, `docs/02` §3, YAML and **all 7 feature photos** (to get exact column names).
- Built B1 under `C:\Users\rishe\GNN_FWA`: `config/settings.yaml`, `config/synthetic.yaml` (every size, rate, ICD code and scenario parameter), `requirements.txt`, `src/common.py`, `src/generate/` (`make_data` entry + `icd_master`, `hierarchy`, `policies`, `hospitals`, `claims`, `scenarios`, `sanity`), `src/checks/check_b1_data.py`. Folder skeleton created for later blocks (`data/reference`, `data/real`, `src/clean|graph|insights|export`, `app`, `notebooks`, `outputs/tables`).
- `python -m src.generate.make_data` → `data/synthetic/{policy_member_table,sourcing_table,claim_table}.csv`, `_planted_truth.json`, `data/reference/icd_master.csv`, `outputs/b1_sanity.txt`. ~7 s. **Byte-identical on re-run and across machines** (pandas 2.3 and 3.0 gave the same hashes).
- `python -m src.checks.check_b1_data` → 29/29 pass (columns, keys, D13 ids incl. skipped numbers, claim→member→policy link, date order, incurred ≤ claimed, D22 ICD format).
- simple-icd-10 2.1.1 verified (task 2): validates `K603`/`K60.3`, returns innermost block + chapter + descriptions. 58 codes / 15 chapters, all pulled from the package (none typed from memory).

### Key numbers (`outputs/b1_sanity.txt`)
- 20,000 policies · 44,438 members · 6,006 parent + 1,500 extension claims · 249 hospitals · 750 intermediaries.
- Premium Rs 44.6 cr · **ICR 74.9%** · claimed LR 102% · median claimed Rs 34.7k · 135 parent claims per 1,000 members (on the high side because the plan fixes 6k claims; lower `n_parent_claims` if it looks off).
- ECR-90: fresh 21% · renewal 26% · port 27%; ECR-30 fresh 0.9% (waiting period, A16).
- Planted: [1] nexus agent lift **8.1×**, agent ECR-90 on fresh 91%, agent #20 of 710 by claims, hospital #2 in Delhi (not #1) · [2] expensive hospital **2.00×** city peers in K80-K87 (n=14), rank #5 in Mumbai · [3] **30** non-disclosure claims, 10–44 days, and 0 background claims with that pattern · [4] **10** chains of 4–6, strictly escalating; background max 4 · [5] **2** ambiguous names (AM + BM), and exactly 2 in the whole table.

### Decisions / changes (also in 00_BIBLE §6)
- New assumptions **A8–A22** (annual term, bank branch fields blank, 0/1 indicators, member age not emitted, fresh waiting period, intimation lag, extension semantics, ICD chapter/innermost block, neutral TPA/bank/product labels, photo column names).
- Column names from the photos: `finalclosuredate_date` (YAML says `finalclosure_date`), `policy_issue_date`, `zone`. B2 task 2 now includes this YAML fix.
- `I10` is not used (no 4-char subcode under D22) → Q8.
- Calibration: `claims.amount_scale = 0.70` gives ICR ≈ 75%. Nexus hospital must stay below 90% of the city's top hospital volume.

### Problems / open questions
- Q1 (demo date) still open. New Q8 (I10 format), Q9 (member age/DOB column?), Q10 (repudiation vs denial).
- Expensive-hospital cell median LOS 4.0 vs peers 3.0 days (small n, sampling noise). Fine for "normal LOS", but B3 should show the LOS distribution, not just the median.
- The user should eyeball ICR / ECR / claim frequency in `outputs/b1_sanity.txt` (last unticked part of B1's done-when).

### Next session starts with
- Block B2, task 1 (`src/clean/parse_claim_id` etc.). First command: `pip install networkx` then `python -m src.generate.make_data` to confirm the data is in place.

---

## Session 4 — 30 Nov 2026 (decisions confirmed + build planning)

### Done
- The user answered the `docs/01` §5 agreement and §8 open questions. All answers are recorded as **bible D9–D24**; remaining guesses are listed as **A1–A7**.
- Created `00_BIBLE.md` (read first: rules, environment, decision log, assumptions, file map, conventions, glossary, handover template), `session_plan.md` (build blocks B1–B6 with tasks and "Done when" checks) and `progress_tracker.md`.
- Updated `README.md` so it points to the bible first.
- Mirrored the bible, plan, tracker and handover to the claude.ai project (`claude/`).

### Decisions / changes (details in bible §5)
- ~20k policies; NetworkX (no Neo4j); build both the static HTML (office laptop, offline, single file) and the Streamlit app (personal laptop).
- `incurred_amount` exists → **ICR** is the primary loss metric (it's `post_decision`).
- Child claim id = `<parent digits>/<n>` (parent `C1009882` → `1009882/1`, `1009882/3`; n can skip).
- Hierarchy people are names only; key = (role, name). Same name under more than one boss = data-quality red flag, shown in the demo.
- Health indicators are member-level; hierarchy is the current mapping only (production fallback rule recorded in D19); agent_code ≠ advisor_code; "target columns" ignored (it was Copilot's wording); ICD level2 = `K603` style.
- Core code must run in a Databricks notebook (pip-installable libraries only).

### Problems / open questions
- Q1: Is the demo still on 1 Dec 2026? If yes, follow the minimum viable path B1 → B4.
- Q2–Q7 (real data only): see `progress_tracker.md`.
- `docs/01` §8 and `docs/02` §3.1 are now slightly stale (bible overrides); they get fixed in B2 task 7.

### Next session starts with
- **Block B1, task 1** (setup), then task 2 (verify `simple-icd-10`). First command: `pip install pandas numpy networkx pyyaml plotly pyvis faker simple-icd-10`.

---

## Session 3 — 30 Nov 2026 (brainstorm and scoping for the manager demo)

### Context
- Demo to the manager on **1 Dec 2026**. Goal: show **scope and utility** of a graph-based FWA project. Full-fledged development only if he likes it.
- **No real data** in this environment → the demo uses synthetic data with the real column names.
- Data we will have: (a) **sourcing level**: policy features (members, premium, health indicators, SI bucket, …) + sourcing channel and hierarchy; (b) **claim data**: claimed amount, ICD (chapter / block / level1 / level2), hospital fields, dates, TPA, bank name, outcome dates. Child (extension) claims exist. **No documents.**
- Hierarchy assumed **ZM → RM → AM → BM → agent**, one such hierarchy per channel. Bank channels use RSM / ASM / SM naming.
- Feature lists: the 7 photos in the claude.ai project (policy, claim and sourcing features).
- User preference: **simple first, expandable iteratively**; brainstorm fully before coding; don't hallucinate; explain concepts.

### What was done
- Read the project images and `plan.md`; researched industry practice (Neo4j/Zurich/Linkurious, claims graphs, medical KG for FWA, ROHINI, IRDAI 2025 fraud framework) and schema-growth literature (Relational Deep Learning, GRAPE, PG-Schema).
- Wrote `README.md`, `docs/01`–`05`, `config/graph_schema_v0.yaml`.

### Key decisions (draft, to confirm with the user)
1. Policy and Claim are **event nodes**; entities (member, hospital, agent, sales person, branch, ICD, channel) are nodes; measurements are properties.
2. **One `SalesPerson` node type with a `role` property** + `REPORTS_TO`, so any channel's hierarchy depth works without schema changes.
3. **ICD as a tree of nodes** (chapter → block → level1 → level2).
4. Hospital key priority: **ROHINI → hospital_code → normalised name + pincode**.
5. Low-cardinality categoricals (zone, SI bucket, product, TPA, bank name) stay **properties** in v0.
6. Every field carries an **available_at** tag (at_issuance / at_intimation / post_decision); post-decision fields are never model inputs.
7. The graph is a **rebuildable view generated from a YAML config**, so new columns cost a config line plus a rebuild.
8. Metric: **claimed loss ratio** (there's no paid amount); **early-claim ratio** at 30/90/180 days, split by business type.
9. Demo stack proposal: Python + NetworkX + Streamlit + pyvis + Plotly, with a static-HTML fallback.

### Open questions (for data owners) — see `docs/01_scope_and_demo.md` §8
Claim → policy/member link; parent claim id; health indicators policy- vs member-level; paid amount; employee codes for ZM/RM/BM; hierarchy history; agent_code vs advisor_code; "target columns"; ICD level meaning.

### Next steps
1. User reviews the brainstorm docs and confirms/changes the decisions above.
2. Build the demo: synthetic generator (with 4 planted scenarios) → config-driven graph builder → metrics/red flags → Streamlit app (hierarchy explorer, agent story, claim 360, hospital 360) + static HTML fallback.
3. Rehearse the demo storyline (`docs/01` §4).

---

## Session 2 — 30 Nov 2026 (earlier)
- Explained how the heterogeneous graph would be built (layers: sourcing, policy, claim, identity), the three utilities (new-policy onboarding card, claim 360, sourcing hierarchy analysis), label-free graph queries, and the architecture. No files written.

## Session 1 — 20 Nov 2026
- Literature review and research plan for label-free GNN FWA detection → `plan.md`.
