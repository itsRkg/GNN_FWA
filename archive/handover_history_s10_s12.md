# Handover history: Sessions 10–12 (archived 9 Dec 2026)

Moved out of `handover.md` in Session 15. Merge into `archive/handover_history.md` (newest first, above Session 9) at the next repo sync.

---

## Session 12 — 7 Dec 2026 (Phase 3 inventory → feature set → graph plan → playbook v2.5 → sprint plan)

### Done
- Reviewed the Phase 3 feature inventory (5 saved `ga` tables, 148 column entries; scope 64,374 labelled cashless claims, 27,864 pos / 36,510 neg = 43.3 %).
- Wrote **`docs/10_feature_set_m1.md`** (label caveats, findings F1–F8, feature tiers, frame SQL, checks K1–K6), **`docs/11_plan_graph_features_and_story.md`** (feature layers L0/L1/L2, folder layout, checks, graph schema, ablation, clustering, GNN collapse, interpretation story, 6-slide flow; §9 now marked superseded where later decisions changed it).
- User corrected data points (S12-P1…P14) → **`docs/12_data_pull_playbook_v2.md`**, now **v2.5**: office AI works in **phases A–E** with step lists (A read past notebooks → reuse sheet; B gap items + hierarchy map stop point; C build tables in a fixed order; D checks + schema card; E hand-back); **all SQL in one notebook `fwa_g_build`** with a fixed cell header; status message after each phase; **one hand-back file `fwa_g_handback_<date>.md`, written only when Risheek asks**, containing results, data card, feature-input map and all SQL; §3.0 carry-over map of Phase 3 columns into the new tables; hospital key = `hospital_code` (not Phase 3 `hospital_key`); gender + member flags from `dim_customer`; keep extra useful columns.
- Wrote **`docs/13_sprint_plan_hackathon.md`**: data scope, day plan Tue 8 → Tue 15, minimum checks C1–C9, what we present.
- Synced the local repo `C:\Users\rishe\GNN_FWA` with the project docs (docs/08–13, handover, decision log, archive); GitHub is not linked to Claude, so the user pushes.

### Decisions / changes
- **Hospital node = `hospital_code`**. **Two scoring stages** (intimation / final bill). ICD un-held. STP/NSTP feature. Gender + member flags from `dim_customer` (flags only from versions before term start). First inception, waiting periods dropped.
- **v1 = L0 vs v2 = graph layers; XGBoost; v1 in parallel with graph checks** (decided).
- **Label known date = `dod + 10 days`** (assumption A25; fallback intimation + 10). Label-based graph features back in; note the assumption on every result; sensitivity check C9 if time.
- **Graph scope confirmed (user):** all scoped cashless claims from 2022 as nodes; training rows = 64,374 labelled claims only; policy-term / member nodes only for terms with a claim; all policies from 2022 only as seller counts + hierarchy source.
- Hierarchy via channel-wise column map → `REPORTS_TO`; user idea S12-I4 = roll-up up the chain.
- **Deadline:** GNN with derived features by **Thu 10 Dec**; hackathon presentation **assumed Tue 15 Dec** (confirm).

### Open
- Confirm the hackathon date. Which stage first (1 or 2) and at which stage the current 65 % model scores.
- Office AI runs `docs/12` v2.5 on 8 Dec (user uploads the past notebooks first; asks for the hand-back file at the end).
- Real label decision date (to replace A25) — user will look.
- Copy A25 + D-decisions of this session into the bible at the next bible edit.
- Still open: platform `_03` torchvision pin.

### Next session starts with
- User brings `fwa_g_handback_<date>.md` (data card + feature-input map + all SQL). Then write the **`v1_xgboost_model/` folder** against the exact `fwa_g_*` names, then v2 graph features (Wed), v3 GNN (Thu) per `docs/13`.

---

## Session 11 — 3 Dec 2026 (S10 prep: data-pull playbook for the office AI)

### Done
- User brought handwritten feature notes (3 pages: member, policy + sourcing/hierarchy, claims). Not final.
- Wrote **`docs/08_data_pull_playbook.md`**: one file for the office-laptop AI assistant. Rules (no inventing, status FOUND/PARTIAL/NOT FOUND/ASK, read-only, 2 stop points), target tables (`fwa_raw_policy`, `_member`, `_claim`, `_claim_label`, optional child-claim / hospital / hierarchy masters), feature wish list with priority + `available_at` tag + names seen in the 30 Nov photos as hints, Phase A discovery (reuse existing workspace assets, information_schema search, sample profiling, discovery sheet + "extra candidates"), Phase B SQL rules (grain proof, key normalisation, fan-out check, filter early, broadcast dims, Delta in scratch schema, 1-month sample first), Phase C checks C1–C15 (D36 list), open questions, deliverables.
- Hierarchy (ZM/RM/AM/BM/SM/supervisor + sourcing agent) taken as **columns on the policy table** (user).

### Decisions / changes
- Channel pulled as filter / hierarchy root only, **not a model input** (user note).
- Coverage data (covered diseases, co-pay, non-payables) **deferred** ("too ambitious"); product coverage checks will be **rule-based, first layer only** (user).
- Child claims: prefer a separate child-claim table / parent-id column; derive from id format (D13) only as fallback (user: "more reliable").
- Which ICD codes define "chronic" = user's decision later; the office AI only reports what exists.
- Flagged by Claude: **Balance SI** and member health fields (PED/chronic/BMI) can leak (change after claims) → only as-at-intimation / as-at-issuance values; office AI must check for history.

### Open
- New meanings to confirm: GEP (earned vs written), STP/NSTP, HS category, tenure. Plus T2/T3 (labels), Q13 (policy/member id on claim), Q14 (first inception), policy number reused on renewal?
- `{{SCRATCH_SCHEMA}}`, `{{CATALOG}}`, window `{{START_DATE}}..{{END_DATE}}` to be given to the office AI by the user.

### Next session starts with
- User returns with the office AI's discovery sheet / DQ report → S10: column map, schema v0.2, label decision, initial graph analysis. Cluster track unchanged (run `run_all.py` on cluster_1; `_03` torchvision pin).

---

## Session 10 — 2 Dec 2026 (cluster_1 install: route C done, env_check 11/11)

### Done
- Confirmed the install request to Naveen matches `requirements-gnnfwa-cluster1-C.txt`. GPU cleanup not a separate ask: removing torch 2.15 + restart drops its nvidia deps; only rule = keep `nvidia-nccl-cu12` (xgboost).
- cluster_1 = runtime **17.3 standard** (not ML; the large cluster is 17.3 LTS ML), Spark 4.0.0, Scala 2.13, E8as_v4 CPU-only (no GPU). Wheels cp312 / manylinux_2_28 confirmed compatible.
- 4 GraphFrames JARs downloaded from Maven Central (SHA-256 match docs/06 §5.3), saved locally to `wheels/libs/` (not in git; consider `.gitignore`).
- Found platform requirement files in the volume (`requirements_01_general_mostly_pinned`, `_02_frameworks_mixed_pins`, `_03_hardware_distributed_mixed_pins`). `_03` has **unpinned torchvision** + deepspeed + `nvidia-nccl-cu12==2.28.3` → likely how torch 2.15 CUDA arrived. cluster_1 also has transformers/tensorflow etc. that our replica test did not include.
- Checked: PyPI torch 2.14/2.15 (CUDA) need `nvidia-nccl-cu13==2.30.7`; pyg_lib exists for torch 2.14 (cpu, cu126, cu130) but **not for any torch 2.15** → GPU torch 2.15 is not an option for the GNN. Databricks Assistant's suggestion `torch==2.0.1` rejected (no cp312 wheels).
- env_check on cluster_1: 9/11, checks 6 (SHAP/transformers) and 10 (MLflow torch) failed with `operator torchvision::nms does not exist` (torchvision built for 2.15). Installing **`torchvision==0.29.0+cpu`** (`--no-deps`) fixed it → **11/11 incl. GraphFrames**.

### Decisions / changes
- `torchvision==0.29.0+cpu` added to `requirements-gnnfwa-cluster1-C.txt`.

### Open
- Platform file `_03` must pin `torchvision==0.29.0+cpu` (CPU index), else a restart reinstalls the wrong one. Ask Naveen.
- `cluster1-observed-constraints.txt` (1 Dec screenshot) may be out of date given the platform files → verify against the cluster before reusing `-c`.
- T12 (nvidia-nccl-cu12 licence) unchanged.

### Next session starts with
- Run `run_all.py` on cluster_1; then R0. Raise the `_03` torchvision pin with the platform team.
