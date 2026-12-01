# Progress tracker

Update at the end of every session (bible §2). Status values: ⬜ not started · 🟨 in progress · ✅ done · ⛔ blocked.

**Demo date:** 1 Dec 2026 per the Session 3 handover — **to reconfirm** (see Q1 below).

## Block status

| Block | Title | Status | Session(s) | Date done | Notes |
|---|---|---|---|---|---|
| B0 | Brainstorm, scoping, planning files | ✅ | 1–4 | 30 Nov 2026 | Docs 01–05, YAML v0, bible, session plan, this tracker |
| B1 | Synthetic data generator | ✅ | 5 | 30 Nov 2026 | Runs in ~7 s, identical on re-run, 29/29 integrity checks. User to eyeball ICR 74.9% / ECR-90 ~21–27% in `outputs/b1_sanity.txt` |
| B2 | Cleaning + graph builder | ✅ | 6 | 30 Nov 2026 | `python -m src.checks.check_b2` → 16/16; 73.6k nodes / 102k edges in ~4 s; 99.6% of claim rows keyed to a ROHINI code |
| B3 | Insights: metrics, peers, red flags | ✅ | 6 | 30 Nov 2026 | `python -m src.insights.run` + `python -m src.checks.validate_planted` → 6/6 (all 5 planted stories found at rank 1). Stories in `outputs/b3_stories.md` |
| B4 | Static HTML (meeting) | ✅ | 6 | 30 Nov 2026 | `outputs/demo_static.html` 7 MB, 9 sections; headless Chrome with network OFF: all sections render, 0 external requests, 0 JS errors. `notebooks/run_all.py` runs end-to-end from a clean folder in ~18 s. Still to do by user: open on the office laptop (B6) |
| PDF | Manager PDF report (D25) | ✅ | 6 | 30 Nov 2026 | `outputs/GNN_FWA_demo_report.pdf`, 5 pages, built last from tested outputs; no nexus/ring story |
| B5 | Streamlit app (personal laptop) | ⬜ | | | Optional for the meeting |
| B6 | Rehearsal and polish | 🟨 | 7 | | Page-by-page review done; 16 wording/model changes applied (`docs/b6_change_log.md`). Left: timed dry run, test HTML on office laptop / Edge |
| C0 | Tech requirements for supervised claim model | 🟨 | 8 | | `docs/06` **v1.0**: pinned + tested stack (replica 11/11, run_all passes), `requirements/`, `notebooks/00_env_check.py`. Waiting: user compliance check, T1–T11, run env check on the real cluster |

## Task checklist

### B1 · Synthetic data
- [x] 1 Folders, `requirements.txt`, `settings.yaml`, `synthetic.yaml`
- [x] 2 ICD master (simple-icd-10 2.1.1 verified; 58 codes / 15 chapters → `data/reference/icd_master.csv`)
- [x] 3 Hierarchy + intermediaries (Agency 5-level, bank 3-level)
- [x] 4 Policies + members (member-level indicators)
- [x] 5 Hospitals (fill rates, name variants)
- [x] 6 Claims + extensions + outcomes + `incurred_amount`
- [x] 7 Planted scenarios 1–5 + `_planted_truth.json`
- [x] 8 Sanity report
- [x] Done-when checks passed (ICR/ECR plausibility: user glance pending)

### B2 · Cleaning + graph
- [x] 1 `src/clean` (claim id, names, hospital key, ICD format)
- [x] 2 YAML → v0.1 (also: `finalclosure_date` → `finalclosuredate_date`, add `policy_issue_date`, `zone` to sourcing — A22)
- [x] 3 Graph builder + derived fields
- [x] 4 AGENT_HOSPITAL projection
- [x] 5 Helpers: ego-graph, sourcing chain, hierarchy ambiguities
- [x] 6 Graph checks + `graph.pkl` + summary
- [x] 7 Doc edits (01 §8, 02 §3.1)
- [x] Done-when checks passed

### B3 · Insights
- [x] 1 Core metrics (ICR, ECR by business type, …)
- [x] 2 Hierarchy roll-ups + sibling comparison
- [x] 3 Agent–hospital lift (shrunk)
- [x] 4 Hospital 360 tables
- [x] 5 Claim red flags
- [x] 6 Card builders + data-quality panel
- [x] 7 Planted-scenario validation
- [x] `b3_stories.md` written from real outputs
- [x] Done-when checks passed

### B4 · Static HTML
- [x] 1 Builder (inline JS only)
- [x] 2 All 9 sections
- [x] 3 Synthetic-data banner
- [x] 4 `notebooks/run_all.py` (Databricks format)
- [x] Offline test (headless Chrome, network off) — Edge + office laptop still to check by user

### B5 · Streamlit
- [ ] 1 Pages: hierarchy, agent, claim 360, hospital 360, data quality
- [ ] 2 Caching, reuse of `src`
- [ ] 3 Sidebar filters
- [ ] Fresh-venv run test

### B6 · Rehearsal
- [ ] 1 Demo script with real numbers
- [x] 2 Number cross-check (all numbers regenerated from outputs after changes)
- [ ] 3 Likely Q&A
- [ ] 4 Timed dry run
- [ ] 5 Tested on the office laptop
- [ ] 6 Final handover + real-data asks

## Open questions / blockers

| # | Question | Blocks | Owner | Status |
|---|---|---|---|---|
| Q1 | Is the demo still on **1 Dec 2026**? If so, run the minimum viable path (B1–B4) and compress sessions | Pace | User | Open |
| Q2 | Exact definition of `incurred_amount` (paid + outstanding? 0 for rejected?) — A1 | Real data only | Data owner | Open |
| Q3 | Is `policy_number` on the claim table, or only `member_id`? — A2 | Real data only | Data owner | Open |
| Q4 | Where does `current_supervisor_*` sit in the chain? — A4 | Real data only | Data owner | Open |
| Q5 | `new_channel` ↔ `sub_channel` mapping — A3 | Real data only | User | Open |
| Q6 | Real column names → `column_map.yaml` — A5 | Real data only | User | Open |
| Q7 | Raw ICD field format (code and description mixed; user cleans) — D22 | Real data only | User | Open |
| Q8 | How does real data store a 3-character leaf code such as **I10** (essential hypertension) in `icd_level2`, which D22 says is 4 characters? Synthetic data avoids I10 for now | Real data only | User | Open |
| Q9 | Is there a member age / DOB column on the policy-member table? (A15: not emitted) | Real data only | Data owner | Open |
| Q10 | Business difference between **repudiation** and **denial** (A19) | Real data only | Data owner | Open |
| Q11 | When a manager (e.g. RM) sells directly, which column holds the seller (own code in `agent_code`?) | Real data only | Data owner | Open |
| Q12 | Real name of the member-level PED flag column (`ped_flag` in synthetic) | Real data only | User | Open |

## Change log
- 1 Dec 2026 — Session 8 (afternoon): docs/06 v1.0 for our own cluster (DBR 18 LTS, dedicated, pinned versions, licences, install routes, F1–F14, B1–B14); requirements/ + notebooks/00_env_check.py; replica tests pass. New T10, T11.
- 1 Dec 2026 — Session 8 (cont.): docs/07_model_build_blueprint.md (signals used three ways; M2/M3/M4 design; proposed blocks R0–R6). A24: 65% likely = recall.
- 1 Dec 2026 — Session 8: direction changed to supervised claim FWA classification with reasons (beat ~65% model). Drafted docs/06_tech_requirements.md; proposed D28–D32 in bible §5.3. Open: T1–T9 in docs/06 §2.
- 1 Dec 2026 — Session 7 (B6): page-by-page review with the user; 16 changes logged and applied (docs/b6_change_log.md); full rebuild + checks pass. Final files delivered.
- 30 Nov 2026 — Session 6: PDF report done (src/export/build_pdf.py, added to run_all). Next: user review; B6 rehearsal; B5 optional.
- 30 Nov 2026 — Session 6: B4 done (static HTML + notebooks/run_all.py). Next: PDF report, then B5/B6.
- 30 Nov 2026 — Session 6: B3 done (12 tables in outputs/tables, insights.json, b3_stories.md, validation 6/6). Next: B4.
- 30 Nov 2026 — Session 6: B2 done (clean → data/processed, YAML v0.1, graph.pkl, 16/16 checks). Next: B3.
- 30 Nov 2026 — Session 5: B1 built and checked. New assumptions A8–A22 in bible §6; new questions Q8–Q10.
- 30 Nov 2026 — Tracker created (Session 4). The user's answers on §5 and §8 of `docs/01` were recorded as bible D9–D24.
