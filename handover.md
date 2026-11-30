# Handover log

Read `00_BIBLE.md` first, then the top entry here. Add a new entry at the top at the end of every session (template: bible §10).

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
