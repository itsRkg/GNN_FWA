# Session decision & ideation log

What this file is (bible D33): the **in-session** record of design / teaching sessions. During a session we log here the
user's concerns, ideas we brainstormed, what was taught, and what was decided (or left open). Append-only, newest
session at the top. Stable decisions are copied to `00_BIBLE.md` §5; the step-by-step roadmap lives in
`sessions/session_plan.md`.

Ids: concerns `S<n>-C<k>`, ideas `S<n>-I<k>`. Status: **open** / **resolved (where)** / **dropped**.

---

## Session 9 — 1 Dec 2026 (night) — teaching: graph data, node attributes, edges, storage

### Concerns raised (by the user unless marked)
| Id | Concern | Status |
|---|---|---|
| S9-C1 | 360 features (claim / hospital / agent): how each derived feature is made, what each contributes, and how to add new ones later. Not finalised | open → S9 part B / S10 |
| S9-C2 | Intimation lag negative = planned admission: **how often does it happen on real data?** | open → DQ check S10 |
| S9-C3 | Data-quality checks are a must before anything else | decided (D36) |
| S9-C4 | Be sure of the data and of an initial graph analysis ("does the graph give signals?") before any model | decided (D34) |
| S9-C5 *(found by Claude while preparing)* | The claim-feature photo lists **no `policy_number`, `member_id` or parent claim id**. The graph needs them: D17 says `member_id` is on the claim table; `policy_number` is still assumption A2; parent id is derived from the claim id format (D13). Without them a claim is an island | open → confirm in S10 |
| S9-C6 *(Claude)* | Follows from S9-C2: if a claim is intimated **before** admission, `dod` (and so `los_days`) cannot be known at intimation. Using LOS as a feature may leak, depending on when a claim is scored (T5) | open → T5, S10 |
| S9-C7 *(Claude)* | For renewal / port policies, `days_since_inception` counts from this policy year's `issue_date`, not from when the customer first joined. That is why early-claim metrics are always split by business type (D8). Is a first-inception / continuity date available? | open → ask data owner |
| S9-C8 *(Claude)* | Photo marks `patient_age`, `rohinicode`, `hospital_pincode` as **string** → cast and validate (non-numeric ages, pincode length 6, ROHINI format) | open → DQ check S10 |

### Ideas brainstormed
| Id | Idea | Status |
|---|---|---|
| S9-I1 | **Feature card** for every derived feature: name, formula, input columns, `available_at`, which 360 it belongs to, why it may point to FWA, DQ check, status (proposed / confirmed / dropped). Adding a feature later = new card + one config line | proposed (D35) |
| S9-I2 | First real-data notebook = **DQ report** (date order, lag sign shares, fill rates, key uniqueness, join coverage, amounts, ICD formats, label coverage). It needs only Spark SQL / pandas, so it may run **before** the route C install | proposed |
| S9-I3 | Initial graph analysis = "does fraud cluster on the graph?": fraud rate of claims whose hospital / agent / member has *earlier* fraud claims vs those that don't (time-cut); degree distributions; agent–hospital lift vs fraud; components | proposed → S10 |
| S9-I4 | Real-data storage layout: one Delta table per node type (`node_<type>`: string `id` = `"<Type>:<key>"`, integer `idx`, attributes) and per edge type (`edge_<type>`: `src`, `dst`, `etype`, `event_date`, edge attributes). `id/src/dst` is what GraphFrames expects; `idx` is what PyG `HeteroData` expects | proposed → fix in S10 |

### Taught this session
- Entity vs event vs attribute → node / node-with-time / property (`docs/02` §1–2).
- The 9 node types and 12 (+1 projection) edge types of schema v0.1, with real rows from `data/processed/*.csv`.
- An edge is just a foreign key on a row: one claim row → 5 edges (policy, member, hospital, ICD, parent).
- Storage today: processed CSVs → `src/graph/build.py` (YAML-driven) → NetworkX `MultiDiGraph` in `outputs/graph.pkl` (73,623 nodes, 101,983 edges, synthetic). Planned: node / edge Delta tables (D29).
- Three levels of analysing tables: one table (profile), joins (degree, coverage, peer comparison), graph algorithms.
- Worked example: claim `C4476912` (synthetic) and the negative-lag check on synthetic data (20.4% negative — **planted by the generator, A17; not a finding**).

### Decisions taken this session (copied to bible §5.4)
D33 session mode + two files · D34 data before model · D35 feature cards (proposed) · D36 DQ checks mandatory · D37 next build session scope.

### Still open at the end of this part
S9-C1, C2, C5–C8; S9-I1–I4; T5 (scoring time).
