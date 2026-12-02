# Session plan (step by step)

What this file is (bible D33): the **roadmap of our step-by-step sessions**. Updated at the **end** of each session:
what is done, what comes next, and the decisions future sessions must respect, so we don't drift.
Detail of each session's discussion: `sessions/decision_log.md`. Engineering blocks (C0, R0–R6) and open questions
T*/Q*: `progress_tracker.md`.

Status: ⬜ not started · 🟨 in progress · ✅ done · ⛔ waiting

## Gates (do not skip)
1. **No model work (R2+) until S10 is done** (D34): final feature list fixed, DQ report on real data reviewed, initial graph analysis shows whether the graph carries signal.
2. Every derived feature has a feature card before it is built (D35, proposed).
3. DQ checks run on every new real-data pull before graph or feature build (D36).

## Steps

| Step | When | Type | Goal | Status | Exit check |
|---|---|---|---|---|---|
| S9 part A | 1 Dec (night) | Teaching | Graph data: nodes, attributes, edges, storage, how we analyse tables | ✅ | User clear on node/edge/storage model (log S9) |
| S9 part B | next in this session or S10 start | Teaching + ideation | 360 features (claim / hospital / agent): how each derived feature is made, what it contributes; draft feature cards | ⬜ | Draft cards for current 360 features |
| **S10** | 2 Dec (target) — when the user brings the final feature list | **Build** | (1) fix the feature list (real columns + availability); (2) map columns, fix graph schema **v0.2** (nodes/edges mostly same); (3) **fraud labels**: present? where? label date? coverage? → how we consume them (target, time-cut features, graph context); (4) **DQ report** incl. how often intimation lag < 0; (5) **initial graph analysis**: does fraud cluster on the graph? | ⬜ | Schema v0.2 + column map written; DQ report saved; label summary per month; signal table (S9-I3) |
| S11+ | after S10 | Build | R0 → R1 … per `progress_tracker.md` (needs cluster_1 install for GraphFrames / PyG parts) | ⬜ | per tracker |

## Decisions future sessions must respect
- D33: sessions run step by step; log in `sessions/decision_log.md` during, update this file after.
- D34: data and graph signal first, model later.
- D35 (proposed): feature cards; new features = card + config line, no code rewrite.
- D36: DQ checks mandatory (start list in bible §5.4).
- D37: S10 scope as in the table above.
- Still in force: D1–D32, A1–A24 (bible). Post-decision fields never inputs (bible rule 8).

## What S10 needs from the user
- Final feature list (column names as in the real tables) with which table each comes from.
- Where the fraud label lives, and whether it has a decision / investigation date.
- Confirm whether `policy_number`, `member_id`, parent claim id are on the claim table (S9-C5).
