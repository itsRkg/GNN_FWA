# Handover log

Read `00_BIBLE.md` first, then the top entry here. Keep only the 3 newest entries; older ones go to `archive/handover_history.md` (bible §2).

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
