# Progress tracker

Update at the end of every session (bible §2). Status: ⬜ not started · 🟨 in progress · ✅ done · ⛔ blocked/waiting.
Detailed history: `archive/handover_history.md`; old block plans: `archive/session_plan.md`.

## Next

0. **S10 (user brings the final feature list):** column map + schema v0.2, fraud-label check and how to use it, DQ report (incl. share of intimation lag < 0), initial graph analysis. No model work before this (D34). Plan: `sessions/session_plan.md`.
1. **Platform team** installs route C + GraphFrames on cluster_1 (`docs/06` §5.3).
2. **On cluster_1:** run `notebooks/00a_cluster_diagnose.py` → `notebooks/00_env_check.py` (expects profile `cluster1-C`, 11/11) → `notebooks/run_all.py`. Bring the output tables. If check 11 fails, decide on GraphFrames (`docs/06` §10, B5/B6).
3. **Then R0** (column map, label join, time split), once T1–T3 are answered.

## Blocks

### Phase 1 — synthetic demo (done)
| Block | What | Status | Result |
|---|---|---|---|
| B0 | Scoping, graph design, planning | ✅ 30 Nov | `docs/02`, `docs/03`, YAML; earlier docs in `archive/` |
| B1 | Synthetic data generator | ✅ 30 Nov | ~7 s, identical on re-run, 29/29 checks |
| B2 | Cleaning + YAML-driven graph | ✅ 30 Nov | 16/16 checks; 73.6k nodes / 102k edges |
| B3 | Insights: metrics, peers, review signals | ✅ 30 Nov | 6/6: all 5 planted stories found at rank 1 without the truth file |
| B4 | Static HTML (offline) | ✅ 30 Nov | 0 external requests, 0 JS errors (headless Chrome) |
| PDF | Manager PDF (D25) | ✅ 30 Nov | 5 pages from tested outputs |
| B6 | Review and polish | ✅ 1 Dec | 16 wording/model changes applied (D27); demo held 1 Dec. Not done: Edge / office-laptop test, timed dry run (no longer needed) |
| B5 | Streamlit app | ⬜ optional | Not started; not needed for the new goal |

### Phase 2 — supervised claim model (current)
| Block | What | Status | Done when |
|---|---|---|---|
| C0 | Tech requirements + cluster setup | ⛔ waiting on platform team | `docs/06` v2.0; route C + GraphFrames replica-tested 11/11 + run_all. Done when 00a + 00_env_check 11/11 + run_all pass **on cluster_1** |
| R0 | Column map + label join + time split on real data | ⬜ | Label counts per month; test window fixed |
| R1 | Snapshot tables (claim, hospital, agent, peer) | ⬜ | Point-in-time checks pass (no snapshot uses data after its date) |
| R2 | M0 rebuild + M1 | ⬜ | Same alert volume as the current model; recall reported |
| R3 | Graph + soft signals + M2 + SHAP reasons | ⬜ | M2 vs M1 vs current model table |
| R4 | 360 screens from snapshot tables | ⬜ | Numbers match model reasons |
| R5 | HeteroData builder + M3 | ⬜ | M3 vs M2 table |
| R6 | M4 + hospital/agent roll-up | ⬜ | Final comparison + reason samples reviewed with investigators |

(R0–R6 detail: `docs/07` §8.)

## Open questions

**Model / data (block R0 needs T1–T3)** — full wording in `docs/06` §2

| # | Question | Owner |
|---|---|---|
| T1 | What exactly is "65%"? Recall at what number of flagged claims, which period? | Current model owner |
| T2 | Fraud label source and **label/decision date** | Data owner |
| T3 | Are only investigated claims labelled? What share? | Data owner |
| T4 | Fraud rate | Data owner |
| T5 | When is a claim scored (pre-auth / intimation / later)? | Business |
| T6 | Current model's features and algorithm | Current model owner |
| T7 | Volumes (claims/year, history, hospitals, agents) | Data owner |
| T8 | Investigator capacity per month | Business |
| T9 | Hospital / agent labels? | Data owner |

**Cluster / compliance**

| # | Question | Owner |
|---|---|---|
| T10 | cluster_1 ML or standard runtime? Access mode (dedicated needed)? | Platform / `00a` |
| T11 | Can the cluster reach Maven Central? (PyPI assumed reachable) | Platform / InfoSec |
| T12 | OK to keep `nvidia-nccl-cu12` (NVIDIA proprietary, via xgboost 3.0.0)? | Compliance |
| T13 | Meaning of the "no open source" rule: separate server or licence? | InfoSec |
| T14 | Confirm proposed decisions D28–D32 (bible §5.3) | User |

**Raised in Session 9 (detail in `sessions/decision_log.md`)**

| # | Question | Owner |
|---|---|---|
| Q13 | Are `policy_number`, `member_id`, parent claim id on the claim table? (not in the claim-feature photo; S9-C5) | Data owner |
| Q14 | Is a first-inception / continuity date available for renewal and port policies? (S9-C7) | Data owner |

**Real-data mapping (synthetic assumptions, bible §6)**

| # | Question | Assumption |
|---|---|---|
| Q2 | Exact definition of `incurred_amount` | A1 |
| Q3 | Is `policy_number` on the claim table? | A2 |
| Q4 | Where does `current_supervisor_*` sit in the chain? | A4 |
| Q5 | `new_channel` ↔ `sub_channel` mapping | A3 |
| Q6 | Real column names → `config/column_map.yaml` | A5 |
| Q7 | Raw ICD field format (code + description mixed) | D22 |
| Q8 | How is a 3-character leaf code like I10 stored in `icd_level2`? | D22 |
| Q9 | Member age / DOB column? | A15 |
| Q10 | Business difference between repudiation and denial | A19 |
| Q11 | When a manager sells directly, which column holds the seller? | D2 |
| Q12 | Real name of the member-level PED flag | A14 |

## Change log (latest first; older entries in `archive/handover_history.md`)
- 1 Dec 2026 night (S9) — Step-by-step session mode (D33) with `sessions/decision_log.md` + `sessions/session_plan.md`; data-first gate (D34); DQ checks mandatory (D36); S10 scope (D37). Teaching: graph data model and storage.
- 1 Dec 2026 evening — Files consolidated on request: lean bible, tracker (merged with session plan), `docs/06` v2.0 (cluster_1 only), handover trimmed; superseded files moved to `archive/`. GraphFrames 0.12.3 confirmed required; route C + GraphFrames re-tested 11/11.
- 1 Dec 2026 18:14 — cluster_1 has no GraphFrames → graphframes-py 0.12.3 + JAR added to route C.
- 1 Dec 2026 17:51 — Install request checked → route C (torch 2.14.0+cpu); no torch 2.15 (no pyg_lib), no xgboost-cpu next to xgboost.
- 1 Dec 2026 — New direction after the manager meeting: supervised claim FWA classifier with reasons; `docs/06`, `docs/07` written; D28–D32 proposed.
- 30 Nov – 1 Dec 2026 — Synthetic demo B0–B4 + PDF + B6 done.
