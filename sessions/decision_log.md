# Session decision & ideation log

What this file is (bible D33): the **in-session** record of design / teaching sessions. During a session we log here the
user's concerns, ideas we brainstormed, what was taught, and what was decided (or left open). Append-only, newest
session at the top. Stable decisions are copied to `00_BIBLE.md` §5; the step-by-step roadmap lives in
`sessions/session_plan.md`.

Ids: concerns `S<n>-C<k>`, ideas `S<n>-I<k>`. Status: **open** / **resolved (where)** / **dropped**.

---

## Session 12 (part 6) — 7 Dec 2026 — office AI workflow and one hand-back file (`docs/12` v2.5)

| Id | Topic | Decision |
|---|---|---|
| S12-D4 *(user)* | Office AI must first read the uploaded past notebooks (.html) and reuse their tested SQL, without touching current tables or jobs | `docs/12` §1a (Phase A): reuse sheet + per-side quick checks |
| S12-D5 *(user)* | **One hand-back file only**, written only when the user asks; everything Claude needs goes in it (results, data card, feature-input map, all SQL) | `docs/12` §5: `fwa_g_handback_<date>.md`, 11 sections; all SQL kept in one notebook `fwa_g_build` and pasted into the file in execution order |
| S12-D6 *(user)* | Instructions must be clear enough for a weaker model (e.g. Sonnet): divided into parts, data recollection first, then table building | `docs/12` phases A–E with numbered steps, "done when" per phase, fixed SQL cell header and template, build order §3.5, status message after each phase |
| S12-D7 *(Claude)* | Phase 3 columns carried into the new tables explicitly | `docs/12` §3.0 carry-over map (claim_v0, scoped DQ table, policy_v0 via issuance row, member_v0, fwa_label_audit_v0); hospital key = `hospital_code`, not Phase 3 `hospital_key` |
| S12-D8 | Push to git | GitHub not linked to Claude; files synced into the local repo `C:\Users\rishe\GNN_FWA`; user commits / pushes |

---

## Session 12 (part 5) — 7 Dec 2026 — label timing assumption; graph size explained

| Id | Topic | Decision / status |
|---|---|---|
| S12-D1 *(user)* | **Label known date (assumption, replaces part 4 item 3)** | `label_known_date = dod + 10 days`. Reason (user): for cashless claims the decision is almost immediate after discharge. If `dod` is missing, fall back to `intimation_date + 10 days` and flag it. **This is an assumption, not data**: note it in every model card and report; the user will look for the real decision date later. To copy to the bible as assumption **A25** at the next bible edit |
| S12-D2 *(user)* | **Reporting earlier claims** | Reasons that cite other claims say **"recent claims before this claim's intimation date"** and count only claims intimated before it (and, for fraud labels, known by then under S12-D1) |
| S12-D3 *(Claude, consequence)* | Label-based graph features (v2c, "earlier positives nearby") | **revived** under S12-D1 |
| S12-C6 *(Claude)* | dod + 10 days may be optimistic for some label sources (e.g. the post-payment fraud list): labels could look known earlier than they really were → backtest slightly optimistic | open → **sensitivity check**: rerun v2c with +10 / +90 / +180 days, and by label source; if the gain falls sharply with a longer lag, report it |
| S12-E1 | Graph size dilemma (user asked how it is solved) | explained: identity-matters items are nodes (claims, policy terms with a claim, their members, hospitals, sellers / managers); policies without a claim enter only as counts (`fwa_g_seller_exposure`). Rough size ≈ 10M+ nodes if all policies were nodes vs ≈ 1–1.5M now (estimates; office AI's T1 gives real counts). v2 features are Spark SQL (size irrelevant); GNN loads arrays once and trains on sampled neighbourhoods. **User confirmed** (all claims from 2022 as structure, 64k labelled as training rows) |

---

## Session 12 (part 4) — 7 Dec 2026 — answers to `docs/11` §9

| # | Question | User answer | Status |
|---|---|---|---|
| 1 | v1 = L0 only vs v2 = graph layers | OK | **decided** |
| 2 | Re-pulls | as stated in part 3 (`docs/12`) | **decided** |
| 3 | Label-known date proxy | "leave this" | dropped in part 4; **superseded by part 5 (S12-D1: dod + 10 days)** |
| 4 | All cashless claims (~432k) as graph structure, labels on 64k | concern: "it will increase the size of the graph" | **decided** in part 5 after the size explanation (S12-E1) |
| 5 | v3 gate (graph-signal lift + v2 > v1) | "needs a discussion" | open → discuss after v2 results |
| 6 | Scoring time | "what do you mean?" | explained (stage 1 at intimation / pre-auth vs stage 2 at final bill; what each may use). Open: which stage first, and at which stage the current 65 % model scores |
| 7 | v1 in parallel with graph checks (D34 change) | OK | **decided** |
| 8 | User's XGBoost points | "we will go with XGBoost" | **decided**: XGBoost for v1 / v2 (no separate points pending) |

---

## Session 12 (part 3) — 7 Dec 2026 — user pointers on claim / policy / member data → playbook v2 (`docs/12`)

### User pointers and how they were taken (these override `docs/10` / `docs/11` where they differ)
| Id | Pointer (user) | Taken as |
|---|---|---|
| S12-P1 | Balance SI is in `vw_claimtab` | Pull (C-1); usable once the check shows it is **as at intimation** and not today's balance or computed after this claim |
| S12-P2 | Hospital code = hospital node (cashless only; code filled and unique per hospital) | **Decided.** `Hospital:<hospital_code>`; ROHINI kept as attribute; C-6 reports codes with > 1 ROHINI / pincode |
| S12-P3 | ICD levels can be used | **Un-held** with a light check (C-5: format, level1/level2 relation, does ICD change at discharge). Was on hold because level2 starts with level1 for only 8.05 % and the timing was unknown |
| S12-P4 | Amounts: FWA is flagged at two stages, (1) intimation / pre-auth and (2) after discharge when the final bill is in | **Decided: two scoring stages.** Stage 1 uses intimation-time fields (estimate, expected dates); stage 2 adds final-bill fields (final claimed amount, dod, LOS). The leak is not the amount itself but values written after the decision (≤ 0 on 6.47 % of positives vs 0.04 % of negatives) → C-2 finds which column is written at which stage |
| S12-P5 | GEP usable, not useful for modelling | Pull for loss-ratio insight (P-2) |
| S12-P6 | STP/NSTP = straight-through vs not, 0/1, in NOC | Feature (issuance) |
| S12-P7 | First inception = issue date; first policy number unknown → leave it | Dropped (renewal years stays the continuity proxy) |
| S12-P8 | Sourcing city / state in NOC | Pull (P-4) |
| S12-P9 | Waiting period → leave it | Dropped |
| S12-P10 | Hierarchy partial because not every channel has it; column meanings change by channel / sub-channel (Agency / agency partner vs Axis BB / HDFC BB) | **Channel-wise column map first** (`fwa_g_hierarchy_column_map`), then unpivot into `REPORTS_TO` edges (§2.4, §3.2) |
| S12-P11 | Agency partner / direct seller = channel values (`new_channel`, `sub_channel`) in NOC | Pull values (P-5); channel stays filter / hierarchy root |
| S12-P12 | Gender in `dim_customer` → should have been pulled | Pull (M-1) |
| S12-P13 | BMI and PED are present in `dim_customer` (user, part 6: both gender and the flags are there) | Pull **all versions with timestamps** (M-1 / M-2); use only the version dated before term start (38,219 / 66,914 health-linked claims had the first version after admission) |
| S12-P14 | Office AI should store data so the graph can be built directly | `docs/12` §3: `fwa_g_node_*`, `fwa_g_edge_*`, side tables, dictionary with `available_at`, contract checks |

### Ideas
| Id | Idea | Status |
|---|---|---|
| S12-I4 *(user)* | **Hierarchy roll-up:** a boss may run the racket while each subordinate shows only 1–2 frauds; aggregating up the chain (agent → BM → AM → RM → ZM) can show a pattern no single agent shows | proposed → v2 L1/L2 features + hierarchy watch-list; needs `fwa_g_edge_reports_to` and the "at issuance vs current" check |

### Decisions taken this part
- S12-P2 (hospital code node), S12-P4 (two scoring stages), S12-P7 / P9 (dropped), S12-P10 (channel-wise map), S12-P14 (graph-ready storage). Rest pending the office AI's checks.

---

## Session 12 — 7 Dec 2026 — Phase 3 feature inventory → M1 feature set (`docs/10`)

### Concerns raised (by the user unless marked)
| Id | Concern | Status |
|---|---|---|
| S12-C1 | Low on time: fix a feature list that makes sense (not all columns) and start the model | open → `docs/10` proposed; K1–K6 pending |
| S12-C2 *(Claude)* | Non-positive claim amount 6.47 % of positives vs 0.04 % of negatives; estimate has ~the same non-positive rows → estimate likely revised after the decision | open → K1, now C-2 in `docs/12` |
| S12-C3 *(Claude)* | Kept NOC row may be post-claim (net premium ≤ 0 on 1,806 scoped claims; cancellation date 99.8 % filled = default?) | open → K2, now P-1 in `docs/12` |
| S12-C4 *(Claude)* | Labels = reviewed claims only (43.3 % positive); trivial accuracy 56.7 %; one source is the current model's retrain data (PMS V4) | open → K6 + ask meaning of PMS labels; T1 |
| S12-C5 *(Claude)* | Extension proxy groups 87 % positive → split leak + strong feature | open → group split; M2 feature |

### Ideas
| Id | Idea | Status |
|---|---|---|
| S12-I1 | Tiered features: A (M1a now), B (after checks), C (M2 time-safe history from all 432k claims) | proposed (`docs/10` §2) |
| S12-I2 | One screen for every candidate: missingness gap by class + single-feature AUC on later months; > 0.75 = leak-suspect | proposed (`docs/10` K3) |
| S12-I3 | Run M1 (tabular) in parallel with G1 instead of after it (relax D34) | **decided** (part 4) |

### Decisions taken this session
- None confirmed yet; all of `docs/10` is a proposal pending K1–K6 and the user's review.

---

## Session 11 — 3 Dec 2026 — S10 prep: data-pull playbook (`docs/08`)

### Concerns raised (by the user unless marked)
| Id | Concern | Status |
|---|---|---|
| S11-C1 | The office AI must not hallucinate tables/columns, and must not be overloaded with context | resolved (`docs/08` §0 rules, statuses, stop points; context kept to §1) |
| S11-C2 | It should also discover features already in the workspace (existing claims model, views) and propose extras | resolved (`docs/08` §4 A1, "extra candidates" list, not auto-added) |
| S11-C3 *(Claude)* | **Balance SI** changes after every claim; member health fields may be overwritten after a claim → leakage | open → office AI checks history (`docs/08` §3.2, §7 q6/q8) |
| S11-C4 *(Claude)* | Policy number may be reused on renewal → policy grain may be (number, policy year) | open → `docs/08` §5 B6 |
| S11-C5 *(Claude)* | Fraud label + label date not in the handwritten notes | open → T2/T3, `docs/08` §3.3 label table |

### Decisions taken this session
- Hierarchy + sourcing agent are columns on the policy table. Channel = filter / hierarchy root, not a model input. Coverage data deferred; coverage checks rule-based first layer only. Child claims from a separate table / parent column preferred, id-format derivation as fallback. Chronic ICD definition = user decides later.

### New meanings to confirm
GEP (earned vs written), STP/NSTP, HS category, tenure.

 1 Dec 2026 (night) — teaching: graph data, node attributes, edges, storage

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
