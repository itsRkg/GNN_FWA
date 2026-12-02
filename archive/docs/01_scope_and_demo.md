# 01 · Project scope and demo plan

Status: **brainstorm v0** (30 Nov 2026). Audience: manager demo (1 Dec 2026). Goal: show **scope and utility**, then get the go-ahead for full development.

---

## 1. One-line pitch

> Connect our policy, sourcing and claim data into one graph, so any policy, claim, hospital or sales manager can be seen in context. Start with visual stories and red flags that need no labels; grow into GNN-based FWA scoring on the same graph.

## 2. The problem in our terms

- FWA hides in **relationships**, not single records:
  - an agent whose book keeps landing at one hospital,
  - a hospital that is expensive for one ICD block,
  - early claims clustering under one branch.
- Today, policy/sourcing data and claim data sit in separate tables. Answering "who sourced this claim's policy, and is that a pattern?" takes manual joins.
- We have **no fraud labels**. So the first value has to come from views and statistics that don't need labels. Models come later and must be judged without labels.

## 3. Scope: in / out / later

| In scope (v0–v1) | Later (needs new data or approval) | Out of scope |
|---|---|---|
| Graph of Channel → hierarchy → agent → policy → member → claim → hospital / ICD | Hashed phone / email / bank account / address → ring detection | Document / image forgery |
| Policy 360, claim 360, hospital 360, hierarchy explorer | Hierarchy history (time-correct attribution) | Auto-rejection of claims (output is always a review queue) |
| Peer benchmarks, early-claim analysis, agent–hospital concentration, LOS / cost outliers | Bill line items, doctor id, pre-auth | Cross-insurer data |
| Red-flag rules as graph queries | Paid / approved amounts | |
| Roadmap and data contract for GNN | Investigator feedback loop | |

## 4. Demo storyline (~15 minutes)

| # | Segment | What the manager sees | Message |
|---|---|---|---|
| 1 | Problem (1 min) | Three disconnected tables | "Fraud lives in the links between them" |
| 2 | The graph (2 min) | Schema diagram built only from our three sources | "Nothing exotic: our own data, connected" |
| 3 | Hierarchy explorer (3 min) | Treemap: channel → ZM → RM → AM → BM → agent, coloured by early-claim ratio; drill into one hot agent | Portfolio quality at every level |
| 4 | Agent story (2 min) | Agent's ego-graph: policies → claims → hospitals; lift table | "Agent–hospital nexus, found without a model" |
| 5 | Claim 360 (3 min) | New claim arrives → timeline, ICD, cost vs peers, sourcing chain, disclosure flag, extensions | What an investigator would see in 20 seconds |
| 6 | Hospital 360 (1 min) | Cost index per ICD block vs city peers | Provider-side waste/abuse |
| 7 | How it grows (2 min) | Table: kinds of change × effort | "Adding a feature is a config edit; new data unlocks new insights" |
| 8 | Roadmap and asks (1 min) | Phases + data asks | Decision: go / no-go |

### Planted scenarios in the synthetic data

Each scenario gives the demo a story to find:
1. **Agent–hospital nexus.** One agent's fresh policies claim early (≤60 days) and mostly at one hospital, with a lift of ~8×. This also pushes up their BM's and AM's early-claim ratios.
2. **Expensive hospital.** One hospital's median claimed amount for one ICD block is ~2× its city peers, with normal LOS.
3. **Possible non-disclosure.** Claims for diabetes (E10–E14) or hypertension (I10–I15) within 45 days on policies whose indicator = 0.
4. **Extension chain.** Claims with 4–6 extensions and escalating amounts.
5. Background: realistic normal behaviour, so the scenarios have to be *found*, not just shown.

## 5. Demo build plan (after this brainstorm is agreed)

| Step | Output | Tooling |
|---|---|---|
| 1 | Synthetic data generator matching our real column names: policies (~5k), members (~12k), sourcing hierarchy (2–3 channels, ~300 agents), hospitals (~150 across ~8 cities), ICD subset (~15 chapters / ~60 codes), claims (~3k incl. extensions) + 4 planted scenarios | Python (pandas, numpy) |
| 2 | Config-driven graph builder | `config/graph_schema_v0.yaml` → NetworkX |
| 3 | Metrics and red-flag queries | pandas + NetworkX |
| 4 | Demo app: hierarchy explorer, agent story, claim 360, hospital 360 | Streamlit + pyvis (interactive graph) + Plotly (treemap, bars) |
| 5 | Fallback: static HTML export of key screens | in case the app can't run in the meeting |

Sizes are deliberately small so the demo runs on a laptop and graphs stay readable.

## 6. Phased roadmap after the demo (rough)

| Phase | Duration | Deliverable |
|---|---|---|
| P0 Demo | now | Synthetic-data demo + these docs |
| P1 Real-data graph | 2–4 weeks | Data contract, entity resolution (hospital via ROHINI, agents), graph v1 on real data, metric definitions signed off |
| P2 Insight screens + RFIs | 4–6 weeks | Claim 360, policy onboarding card, hierarchy explorer, hospital 360, red-flag queue |
| P3 Unsupervised + GNN | 8–12 weeks | Baselines (Isolation Forest on graph features), self-supervised heterogeneous GNN, label-free evaluation |
| P4 Identifiers + feedback | after approvals | Hashed identifiers → ring detection; investigator feedback → PU / weak supervision |

## 7. Asks for the manager

1. Go-ahead for P1 with access to policy, sourcing and claim tables (masked).
2. A data-owner contact to answer the open questions below.
3. Agreement in principle to explore hashed identifiers (phone / email / account) for P4.
4. One claims/investigation SME for ~1 hour a week to validate red flags and stories.

## 8. Open questions for data owners

> **Update 30 Nov 2026 (Session 4–6):** these were answered by the user and are recorded as decisions D9–D24 in `00_BIBLE.md` §5. Remaining unknowns are assumptions A1–A22 (bible §6) and questions Q1–Q10 in `progress_tracker.md`.

1. Does the claim table carry **policy number and member id**? (The graph depends on this.)
2. How are **child/extension claims** linked to the parent — is there a parent claim id?
3. Are chronic/diabetes/hypertension/hyperlipidemia indicators **policy-level or member-level**?
4. Is there a **paid / approved amount**, or only the claimed amount?
5. Do ZM / RM / BM have **employee codes** (names alone are unsafe keys)?
6. Is there **hierarchy history**, or only "current_" mappings?
7. How do **agent_code** and **advisor_code** overlap?
8. What are the "**target columns**" in the base table?
9. ICD fields: is level2 the 4-character code (e.g. E11.9) and level1 the 3-character category (E11)?
