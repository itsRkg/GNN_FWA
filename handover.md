# Handover log

Read `00_BIBLE.md` first, then the top entry here. Keep only the 3 newest entries; older ones go to `archive/handover_history.md` (bible §2).

---

## Session 15 — 9 Dec 2026, early morning (pivot to label-free 360 views → notebook 22 + office-AI brief)

### Done
- Agreed the 360-view design with the user (decisions below), then wrote **`notebooks/22_360_views.py`** (cells V-00 … V-09): claim frame for the view period → **data-quality gate** (fill % per input; lens runs only if all inputs ≥ 70 % valid) → **Hospital 360** vs same-city hospitals (new-business share, early claims, hospital × diagnosis group **mix lift + bill (claimed-amount) index + stay index**, growth vs city, deduction on paid claims only if the gate passes, top-seller share info; 4 platform codes never red) → **Seller 360** vs same branch AND same sub-channel (first-year claim rate, early claims, out-of-city, **seller → hospital funnelling within city, top 1 % of eligible pairs flagged**) → **manager roll-up** (h1, vs channel sheet) → **Branch 360** vs same sub-channel (+ branch × diagnosis mix and bill index) → **Claim 360** nine signals (S4 same-stay off) + signal score → **discrepancy check** (only place labels appear: claims, % reviewed, % of reviewed discrepant, share of claims vs share of discrepant; incl. top-1 % funnel pairs) → HTML + PNGs + JSON into `OUT_DIR=/tmp/views_360_out`, copied with `dbutils.fs.cp(f"file:{OUT_DIR}", VOL_DIR, recurse=True)`; if `VOL_DIR` is empty / not `/Volumes/…` the notebook prints "Add the path" and skips the copy → V-09 hand-back (aggregates only).
- Tested end to end on synthetic `fwa_g`-shaped tables (generator extended with amounts, ICD block, cities, health versions, approved amounts, branch names): clean run, all `fwa_g_360_*` tables saved. Fixes from the test: Spark could not save mixed NA columns (helper `_spark_safe`), seller / branch codes normalised (UPPER TRIM) across ctx and exposure, legend moved off bars.
- Wrote **`docs/15_360_views_brief.md`** for the office AI: run steps, `VOL_DIR` rule, stop conditions, gate reading, plain meaning of every lens and threshold, outputs, hand-back rule 6, and the layout for a new section "360 views: where to look first" in the Claude Doc "FWA Claims Graph — What We Built" (numbers only from the run; `[to fill from run]` otherwise; synthetic numbers never used).
- Saved the office AI's fwa_g hand-back (8 Dec) as `docs/handbacks/fwa_g_handback_20261208.md` and split its §11 SQL into **`sql/fwa_g_build/`**: one file per notebook cell (90 cells: 24 Phase B, 47 Phase C, 17 Phase D, 2 ad hoc), run order kept, failed / superseded cells marked in the file name, `README.md` index with "which file builds each table" (28 tables). Splitter: `scripts/split_handback_sql.py`. Repo copy on Risheek's laptop; project holds the index only.
- Moved Sessions 12, 11, 10 out of this file into `archive/handover_history_s10_s12.md` (merge into `archive/handover_history.md` at the next sync).

### Decisions / changes (user, 9 Dec 02:50 and 03:10)
- Peers: sellers vs branch AND sub-channel (one table; red only if high vs both); hospitals vs same city; branches vs same sub-channel; managers vs channel sheet.
- Gate: ≥ 70 % non-null, positive / valid values or the lens is skipped. `approved_amount` strict rule (> 0, ≤ claimed) may fail because rejected / pending claims carry 0 → deduction lens then skipped (an INFO row shows plain fill).
- ICD mix tables (hospital × dx, branch × dx) carry **claimed-amount lift (bill index)** too. Diagnosis group = ICD block if it passes the gate, else ICD level 1 (cleaned to `[A-Z][0-9]{2}`).
- Funnelling = top 1 % of eligible seller → hospital pairs (≥ 10 seller claims in the city, ≥ 5 at the hospital); discrepancy check shows how discrepant claims fall in that 1 %.
- First-year claim rate replaces claims per 100 policies: new-business policies sold 2022-01-01 … 2025-08-31 with a cashless claim within 365 days ÷ all such policies sold (`fwa_g_seller_exposure`); ≥ 30 policies.
- Chronic list v1 (ICD-10 3-char, from AHRQ CCIR / CMS CCW / IRDAI PED examples) for S9; S9 also needs no PED at the first health record.
- On hold: same-stay signal (child-claim check), loss ratio / premium.
- Thresholds [CHOICE, tunable]: share lifts 1.5, mix 2.0, bill / stay 1.5×, growth 2.0× city, deduction +10 pts, min 20 claims / 10 per cell / 30 per peer cell.

### Open
- Office AI runs notebook 22 per `docs/15` (needs the `VOL_DIR` path from Risheek) and returns the V-09 printout + gate table.
- City spelling between member and hospital sources (aliases list may need more entries; notebook warns if < 30 % match).
- Not mirrored this session: `sessions/decision_log.md`, `progress_tracker.md`, `sessions/session_plan.md`. ICD cleaning task (Claude Doc task list) still open.

### Next session starts with
- Read the notebook 22 hand-back: gate table first, then counts of red entities, discrepancy check. Then add the "360 views" section to the Claude Doc with real numbers only.

---

## Session 14 — 8 Dec 2026, night (story hand-back reviewed → structure doc + plain-language walkthrough)

### Done
- Office AI ran notebooks 20 + 21 (hand-back `fwa_g_story_handback_20261208`). All checks passed (F04 0 mismatches). Verdict NO-GO for a predictive GNN: memory test best Hospital top-third 1.16×; structure patterns ≤ 1.28× (same stay); quick model PR-AUC F0 0.778 / F1 0.774 / F2 0.773; accuracy 0.687 vs trivial 0.563. Real positives: concentration beyond chance (51 hospitals ≥ 1.5× vs ~6 by chance; 27 hidden-manager teams vs ~6.8, p = 0.005); rolling member / policy track record 1.36–1.39× (AUC ~0.69) but only ~5% coverage.
- User feedback: notebook 21 too complex and "AI-looking"; manager and user won't follow it. Need a simple, honest hackathon story.
- Wrote a Claude Doc for the manager: "FWA Claims Graph — What We Built" (diagram, nodes, edges, table guide with PK / join keys, 107 features by family, importance by group, data rules and limits): https://claude.ai/artifact/MucqyKtqcW2rhknX1dijs1
- Explained notebooks 20 / 21 in plain language (chat).

### Decisions / changes
- Drop from the story: rings (S07), clustering index, cross-source memory test as headline, pass/fail gates. Keep in plain words: concentration (hot hospitals, manager teams), repeat-member track record, model with reasons.
- Do not claim graph features improve accuracy (they did not in the preview).
- **User note (9 Dec):** the S04 memory / rolling test (thirds, shrunk O/E, within-month AUC) is too complex to convince the manager or stakeholders. Replace it in the story with a simpler view (e.g. "claims at hospitals / members with an earlier discrepant review vs those without", same-month comparison stated in one line). S04 is analysis only; it does not change the model features.
- **User decision (9 Dec, 02:20):** stop the label-based S-analysis (labels carry investigator-selection bias; O/E too hard to explain). Pivot to **label-free 360 views with peer lifts**, as in the 1 Dec synthetic demo (`demo_static.html`): claim 360, hospital 360 (incl. ICD-mix and cost lift within city), agent 360 with roll-up to bosses (peer = same branch / channel), and new **branch 360**. Brainstorm in progress; next = agree the metric list, then a simple notebook 22.
- **User decisions (9 Dec, 02:50):** peers = branch AND sub-channel (both columns in one table); every lens needs a data-quality gate first: fill rate of non-null, positive values ≥ 70% or the lens is dropped; out-of-city lens OK (current address caveat); loss ratio and premium on hold; all 9 claim signals kept, used where the claim has the data. Same-stay signal on hold until child-claim numbering is checked (child claims have different amounts). Deduction % only if its fill / quality check passes (approved amount ≈ 0 on 97% of discrepant claims, so it is outcome-like). Chronic-disease signal: start from a web-sourced ICD-10 chronic list (AHRQ CCIR, CMS CCW, IRDAI PED examples). Label check for flagged entities = simple table: claims, % reviewed, % of reviewed found discrepant, flagged vs rest, PMS period only.

### Next session starts with
- Brainstorm the simple story with the user; then a short v2 notebook: small curated graph-feature set vs claim-row model on the same split, plus hot-hospital / manager-team lists and one case view.

---

## Session 13 — 8 Dec 2026 (fwa_g hand-back → time-safe graph features + graph-signal story for the manager)

### Done
- Read the office AI's `fwa_g_handback` (8 Dec): 27 `fwa_g_*` tables, all MUST tables present; T2 member orphans fixed by D02b (D01/D02 not re-run; user: ignore those claims).
- Wrote **`notebooks/20_graph_features_build.py`** (cells F00–F04): `fwa_g_claim_ctx` (one row per claim: keys in every relation, early90, new-business flag, label, A25 label-known date, house-seller / aggregator flags); `fwa_g_entity_asof` (one window pass over claim events + label events per entity, strictly earlier day; 9 relations: member, policy term, hospital, agent, agent × hospital, hierarchy h0/h1/h2, branch); `fwa_g_feat_graph_v0` (one row per claim: counts all / 365 / 90 d, early-claim and new-business shares, known labels / positives + shrunk rate, `*_prek` = labels of claims before 2024-03-01 only, pair share / lift, agent claims per 100 policies sold from seller exposure, same-stay flag). F04 = brute-force self-join cross-check.
- Wrote **`notebooks/21_graph_signal_story.py`** (cells S00–S10b): coverage; **memory test** (entity record before Mar 2024 → 2025–26 claims in thirds, O/E vs intimation-month share, ordered by hop distance) + rolling A25 version; concentration vs 200 within-month relabellings + hidden-manager pattern (h1 team hot, top seller ≤ 1/3); structure-only signals (risky-end quintile O/E, within-month AUC); rings (Louvain on strong agent → hospital ties before the cut, tiers scored on 2025–26); quick XGBoost ablation F0 claim row / F1 + structure / F2 + history (train Mar–Oct 2025, val Nov–Dec 2025, test 2026), within-hospital AUC, SHAP share by relation, graph-caught count, internal case candidates; pre-set gates → verdict; self-contained HTML + PNGs + `story_numbers.json`; S10b hand-back block (aggregates only).
- Wrote **`docs/14_graph_signal_story_brief.md`** for the office AI: rules, run steps with stop conditions, manager story (8 slides with headline templates, storyline chosen by verdict, caveats, one-pager), hand-back template `fwa_g_story_handback_<date>.md`.
- Tested both notebooks end to end on synthetic `fwa_g`-shaped tables (PySpark 4.0.0, ANSI on; xgboost 3.0.0; no sklearn needed): clean run, F04 0 mismatches. Bug caught: `LIKE '%NEW%'` matched "Renewal" → now `LIKE 'NEW%' OR '%FRESH%'`. Design fixes from the test: memory groups by thirds of the entity's earlier O/E (big entities always had ≥ 1 earlier positive), hot entity = O/E ≥ 1.5, structure O/E taken at the risky end, not the max bin.

### Decisions / changes
- **Story** = "does a claim's neighbourhood tell us something its row can't?" **Hero = memory test**: knowledge frozen at Feb 2024 (GDNA / fraud-list labels), tested on 2025–26 claims (PMS labels) after the 12-month label gap → independent of A25 and of label-source quirks.
- Every comparison = **O/E vs the intimation month's positive share**; concentration vs within-month random relabelling.
- **House / channel seller codes** = agent codes with ≥ 1,000 claim-linked terms → flagged, excluded from agent / pair / ring features. 4 aggregator hospital codes excluded from pair and rings.
- Quick ablation is a **preview** (fixed params, stage-1 view, no amounts); F2 uses A25.
- **Gates [CHOICE, fixed before results]:** G1 memory top-third O/E ≥ 1.3 (lower CI ≥ 1.1, n ≥ 300); G2 ≥ 2 label-free patterns with risky-end O/E ≥ 1.3 (lower CI ≥ 1.1) and within-month AUC ≥ 0.55; G3 PR-AUC gain ≥ 0.02 and within-hospital AUC ≥ 0.60. Verdict GO / PARTIAL / CHECK / NO-GO drives the storyline.
- `v1_xgboost_model/` folder not written yet; S08 stands in until the v2 build.

### Open
- Office AI runs notebooks 20 → 21 per `docs/14`, returns `fwa_g_story_handback_<date>.md`.
- Confirm the new-business value of `business_type` (F01-CHK) and the house-seller list (ASK 7).
- A25 real decision date; hackathon date; current model's 65 % on the same test claims.
- Not mirrored this session: `sessions/decision_log.md`, `progress_tracker.md`, `sessions/session_plan.md` (decisions are listed above; copy at the next sync). User syncs the local repo.

### Next session starts with
- Read the story hand-back: verdict, which relations carry signal (S04 / S05), structure patterns (S06). Then v2 XGBoost (full ablation with the graph features that showed signal) and v3 GNN (2-layer hetero GraphSAGE; edge types = relations with signal; hubs removed; within-hospital AUC on every model).
