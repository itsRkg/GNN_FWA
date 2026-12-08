# 14 · Office AI brief — graph-signal analysis and the manager story

**For:** the office AI assistant in Databricks (cluster_1). **From:** Risheek (GNN_FWA). **Written:** 8 Dec 2026.
**Read this whole file before running anything.** Follow the steps in order. Each step has a "done when".

---

## 0. What you are doing

1. Run two notebooks on the `fwa_g_*` tables you built on 8 Dec:
   - `20_graph_features_build.py` builds time-safe graph features (one row per claim).
   - `21_graph_signal_story.py` tests whether the graph carries FWA signal and writes an HTML report, PNG charts and `story_numbers.json`.
2. Turn the outputs into a **manager story**: a one-page summary and 8 slides (§4), using **only numbers the notebooks printed**.
3. Write **one hand-back file for Claude** (§6). It holds aggregates only.

You do **not** design new analyses, change definitions or tune thresholds. The question is fixed: *does linking claims to their members, policies, hospitals, sellers, managers and branches show FWA patterns that a single claim row cannot, and is a GNN worth building?*

---

## 1. Rules (always)

| # | Rule |
|---|---|
| R1 | Run cells **as written, in order**. Allowed fixes: a table or column name that differs in the workspace, an environment error (e.g. a missing library), and the `business_type` CASE in F01 (Step 2). Log every change: cell id, old → new, why. **Never** fix an error by deleting a check, loosening a filter or changing a date, threshold or gate. |
| R2 | **No invented numbers.** Every number in the story or hand-back must come from a printed cell output, a `fwa_g_story_*` table or `story_numbers.json`. Copy, don't round up. If a number is missing, write "not available". |
| R3 | **Content rule 6.** Hand-back to Claude: counts, rates, O/E, AUC, codes of sellers / managers and hospital names only. **No claim numbers, member codes, policy numbers or person names.** The manager report may show seller / manager codes and hospital names, never person names, and claim numbers only masked (last 4 digits). |
| R4 | Write **only** these new tables: `fwa_g_claim_ctx`, `fwa_g_entity_asof`, `fwa_g_feat_graph_v0`, `fwa_g_story_*`. Everything else is read-only. |
| R5 | Words: say **"discrepant"** (that is what the label is), **"review signal"**, **"pattern"**. Never "fraudster", "fraud proven" or a person's name. |
| R6 | Choose the storyline that matches the scorecard verdict (§4.3). Never present a failed gate as passed. |
| R7 | If a stop condition is hit (Steps 2–3), **stop and report**. Do not build the story on a broken run. |

---

## 2. Inputs (built 8 Dec) and what to expect

| Table | Expected rows |
|---|---|
| `fwa_g_node_claim` | 432,140 |
| `fwa_g_label` | 64,374 (27,864 discrepant) |
| `fwa_g_edge_claim_policy` | 431,936 |
| `fwa_g_node_policy_term` | 303,543 |
| `fwa_g_term_hierarchy_v0`, `fwa_g_edge_claim_same_stay` (11,412), `fwa_g_seller_exposure`, `fwa_g_node_member`, `fwa_g_edge_member_policy`, `fwa_g_node_hospital` (14,255) | as in the 8 Dec hand-back |

Catalog / schema: `abhi_bi_platform_prod.ga` (parameter `CAT` in the first cell of each notebook).

---

## 3. Steps

### Step 1 · Import the notebooks
- Workspace → Import → File → choose `20_graph_features_build.py`, then `21_graph_signal_story.py`. They are in Databricks source format: the lines `# COMMAND ----------` become cell breaks and the `# MAGIC %md` lines become text cells.
- If import is not possible: create a Python notebook and paste each block between two `# COMMAND ----------` lines into its own cell.
- Attach **cluster_1**. Libraries needed: pandas, numpy, matplotlib, xgboost (installed), networkx (installed). No scikit-learn is needed.

**Done when:** both notebooks are open and attached, and you can see cells F00…F04 and S00…S10b.

### Step 2 · Run notebook 20 (feature build, about 5–15 min)
Run F00 → F04 in order. After each `-CHK` cell, copy its output into your notes (it goes into the hand-back).

| Cell | Check | Stop if |
|---|---|---|
| F01-CHK (1st table) | rows = claims = **432,140**; labelled = **64,374**; with_term = **431,936** | rows ≠ claims, or labelled ≠ 64,374 |
| F01-CHK (2nd table) | list of **house / channel seller codes** (≥ 1,000 claim-linked terms). Expect 5100357 (Policy Bazaar) and 5100003 (Direct Telesales) among them | the list is empty |
| F01-CHK (3rd table) | `business_type` values vs `is_new_business` | see the note below |
| F02-CHK | for every `etype`: rows = claims; `impossible_rows` = **0** | impossible_rows > 0 |
| F03-CHK | rows = claims = 432,140; same_stay_claims = **11,412** | rows ≠ 432,140 |
| F04 | `mismatch_n_365`, `mismatch_lab_known`, `mismatch_pos_known` all **0** (this proves the time logic) | any mismatch > 0 |

**Note on business_type:** `is_new_business` = 1 when the value **starts with "NEW"** or contains "FRESH". If the new-business value looks different (e.g. "FRESH" with another spelling, or "NB"), edit only that CASE line in F01 (allowed change, R1), log it, and re-run F01 → F04. "Renewal" and "Rollover/Port" must be 0.

**Done when:** all checks pass. Send Risheek a 3-line status: "Notebook 20 done: rows …, house codes …, F04 mismatches 0".

### Step 3 · Run notebook 21 (analysis, about 10–20 min)
Run S00 → S10b in order. The first cell prints where outputs go (`OUT_DIR`).

| Cell | What to check | Stop if |
|---|---|---|
| S00 | prints `outputs go to …` | — |
| S01 | the glance table has counts (not None) for most rows | — (None = table missing; note it) |
| S02 | `labelled claims: 64,374`; test pool printed (expected ≈ 36,000 claims from Mar 2025) | labelled ≠ 64,374 |
| S03–S07 | each prints a table; S05 prints `hidden-manager pattern: {...}`; S07 may print `S07 skipped` (then note the error and carry on) | a Python error that stops the notebook (other than S07) |
| S08 | prints `train … | val … | test …` sizes. Expect train ≈ 12,700, val ≈ 3,800, test ≈ 20,000. Prints `graph-caught at 30% alert: {...}` | train or test < 1,000 |
| S09 | prints the **verdict** sentence | — |
| S10 | prints `report: …/fwa_graph_signal_report_<date>.html` and the JSON path, and shows the report | — |
| S10b | prints the hand-back block (numbers + markdown tables) | — |

**Done when:** the HTML report shows charts S04, S05, S06, S07 (if not skipped), S08 and the scorecard.

### Step 4 · Get the files out
- If `OUT_DIR` is inside the workspace (default: a folder `fwa_g_story_out` next to the notebook), download the HTML file and the PNGs from the workspace file browser.
- If it fell back to `/tmp/fwa_g_story_out`, copy to a volume Risheek names:
  `dbutils.fs.cp("file:/tmp/fwa_g_story_out", "/Volumes/<catalog>/<schema>/<volume>/fwa_g_story_out", recurse=True)`.
- The HTML is self-contained (images inside, no internet needed), so it opens on the office laptop.

### Step 5 · Build the manager story (§4)
Write the one-pager and the 8 slides with the PNG charts. Fill every `{slot}` from `story_numbers.json` or the tables. Keep each slide to a headline, one chart and at most 3 bullets.

### Step 6 · Write the hand-back for Claude (§6)
Only when Risheek asks. File name `fwa_g_story_handback_<YYYYMMDD>.md`.

---

## 4. The story for the manager

### 4.1 The idea in one paragraph (use as the opening)
> FWA in cashless health is rarely one bad claim on its own. It shows up as a seller whose new policies turn into early admissions, a hospital that keeps receiving one seller's customers, or a manager whose whole team runs hot. A claim row cannot see any of that. We linked all 432,140 cashless claims since 2022 to their members, policies, hospitals, sellers, managers and branches, and asked a simple question with a strict test: **does a claim's neighbourhood tell us something its own row cannot?** Every number below uses only information available before the claim was intimated, and is compared with what we would expect for that month, or with what random chance produces.

### 4.2 Why this is not "simple statistics" (say this when presenting)
1. **Every number is about links, not one row.** The member's earlier stays, the hospital's history, the seller's book, and the manager two levels up are all properties of the graph.
2. **Time-safe.** A claim only sees claims intimated on earlier days and labels known before its intimation date.
3. **Fair baseline.** The discrepant share swings from 21 % to 69 % by month as the label source changes, so we compare against **O/E** (observed ÷ expected for the same month), not raw rates.
4. **Out-of-time, cross-source test.** In the memory test, knowledge is frozen at Feb 2024 (GDNA labels). It is then tested on 2025–26 claims labelled by a different source (PMS), after a 12-month gap with no labels at all. The data's weakest point, the label gap, becomes the strictest test.
5. **Against chance.** Concentration is compared with 200 random relabellings within each month.

### 4.3 Pick the storyline from the S09 verdict

| Verdict starts with | Headline of the deck | Tone |
|---|---|---|
| **GO** | "The graph sees FWA patterns a claim row can't — and the model gets better with them. Next: the GNN." | confident, with caveats |
| **PARTIAL** | "The graph carries real, explainable FWA patterns; turning them into accuracy is the next step." | lead with slides 3–6 and the explanation value; model slide as "first preview" |
| **CHECK** | "The model gains with graph features; we are checking that the gain is genuine before claiming it." | lead with the method and slide 7; do not oversell |
| **NO-GO** | "On current labels the graph adds little accuracy; its value is in investigation views." | honest; slides 5–6 as investigation tools; recommend XGBoost on claim features |

### 4.4 Slides (chart file → headline template → talk track)

**Slide 1 — The blind spot / what we built.** No chart. Draw (or describe) one claim in the middle with arrows to member, policy term, hospital, seller → front-line seller → manager → manager, and branch.
Headline: *"A claim row sees one claim; the graph sees its whole neighbourhood."* Bullets: node counts from S01 (claims, members, policy terms, hospitals, agents, managers + FLS, branches); "{labelled_claims} labelled claims; {test_pool_claims} of them from Mar 2025 onward form the test pool."

**Slide 2 — How we tested it (fair test).** No chart, or a simple timeline: 2022 → Feb 2024 (knowledge: GDNA labels) | Mar 2024 – Feb 2025 (no labels) | Mar 2025 – Aug 2026 (test: PMS labels).
Headline: *"Frozen knowledge, a 12-month gap, a different label source."* Bullets: the 5 points of §4.2 in short form.

**Slide 3 — Fraud remembers its neighbours (hero).** Chart `s04_memory_test.png`; table `memory_test`.
Headline template: *"Claims whose {memory_best[0].relation} had the worst record before Mar 2024 were {memory_best[0].top_oe}× as likely to be discrepant in 2025–26; those with the best record: {memory_best[0].low_oe}×."*
Talk track: read the left panel top to bottom. Rows are ordered by **distance in the graph**: member, policy, hospital (1 step), seller / FLS / branch (2 steps), managers (3–4 steps). Point out which relations separate (dark dot far right of light dot) and how far up the chain the signal still shows. The right panel (rolling, A25) is what a live model would use.
GNN insight (say it): *"The relations that separate are the edges the GNN should use; a signal that reaches 3–4 steps means we feed entity history into the nodes so a 2-layer GNN can see it without over-smoothing."*

**Slide 4 — Concentrated beyond chance + hidden managers.** Chart `s05_concentration.png`; tables `concentration`, `hidden_managers` (codes only).
Headline template: *"{concentration[Hospital].hot_entities_observed} hospitals run ≥1.5× the expected discrepancy; random chance would give about {…hot_entities_by_chance}."*
Second line: *"{hidden_managers.observed} managers have a hot team (≥ 1.2× expected, ≥ 10 discrepant claims, ≥ 3 sellers) although no single seller carries more than a third of it (chance: about {hidden_managers.chance_mean}). Only a roll-up through the hierarchy shows this."* If observed is not clearly above chance (p_value > 0.05), say "no hidden-manager pattern beyond chance" and keep only the first line.
Caveat: hierarchy = current mapping, not at issuance.

**Slide 5 — Patterns that need no labels.** Chart `s06_structure_signals.png`; table `structure_signals`.
Headline template: *"Without using any labels, {top pattern} flags claims at {riskiest_bin_oe}× the expected rate."*
Talk track: these patterns come only from how claims, policies, sellers and hospitals connect (early claims on a seller's book, a seller funnelling customers to one hospital, repeat stays). They work for **new** hospitals and sellers with no fraud history, and they are **not** driven by where investigators looked. Mention 2–3 with risky-end O/E ≥ 1.2; skip those near 1.0.

**Slide 6 — Rings.** Charts `s07_ring_tiers.png`, `s07_ring_pictures.png`; tables `ring_tiers`, `ring_top`.
Headline template: *"{rings.rings} seller–hospital rings found from 2022–Feb 2024 referral patterns; the riskiest third ran at {tier high oe}× in 2025–26."*
Talk track: a ring = sellers who send most of their customers to the same hospitals far more than expected. Show one picture: what an investigator would open. If S07 was skipped, drop this slide.

**Slide 7 — Does it improve the model?** Chart `s08_ablation.png`; tables `ablation`, `shap_family`.
Headline template: *"Same model, same claims: PR-AUC {F0} → {F1} → {F2}; at a 30 % alert rate it catches {graph_caught.caught_by_graph_only} discrepant claims the claim-row model missed."*
Bullets: (1) within-hospital AUC {…} shows the model ranks claims **inside** the same hospital, not just "bad hospital"; (2) {share}% of the model's evidence comes from links (SHAP shares); (3) accuracy {…} vs trivial {trivial_accuracy}. **Do not compare with the current model's 65 % yet**: it is measured on different claims. Say "comparison on the same test claims is next".
Label: *"Quick preview with fixed settings; full v2 model follows."*

**Slide 8 — Decision and next steps.** Table `scorecard`.
Headline: the verdict sentence from S09, word for word.
Next steps (GO / PARTIAL): v2 XGBoost with graph features (full ablation) → GNN (2-layer heterogeneous GraphSAGE on the same graph; claim nodes carry their features; house codes and aggregator hospitals removed; within-hospital AUC tracked so the GNN does not simply learn "bad hospital") → case files per flagged claim (reason text + neighbourhood picture).

### 4.5 Caveats (put the short form on every slide that uses labels)
- Labels exist only for **reviewed** claims (43 % discrepant), so results describe which reviewed claims turn out discrepant.
- Label-known date assumed = discharge + 10 days (**A25**); the memory test does not depend on it.
- Expected = the month's discrepant share (labels change source and level over time; no labels Mar 2024 – Feb 2025).
- Sales hierarchy = **current** mapping, applied to old policies.
- House / channel seller codes and 4 aggregator "hospital" codes (Visit Health, Phasorz, Plunes, SVAAS) are excluded from seller, pair and ring views.
- These are **review signals**, not proof of fraud.

### 4.6 One-pager (fill and keep to one page)
```
Does the claims graph carry FWA signal?  ({date})
Verdict: {verdict}
1. Memory test: {best relation} worst-third {top_oe}× vs best-third {low_oe}× (knowledge frozen Feb 2024, tested 2025–26).
2. Concentration: {n} hospitals ≥1.5× expected vs ~{chance} by chance; {k} hidden-manager teams vs ~{m} by chance.
3. Label-free patterns: {pattern 1} {oe1}×, {pattern 2} {oe2}×.
4. Rings: {rings} rings; riskiest third {oe}× in 2025–26.
5. Model preview: PR-AUC {F0} → {F2}; +{caught} discrepant claims caught at 30 % alert; within-hospital AUC {…}.
Caveats: reviewed-claim labels; A25; current hierarchy; review signals only.
Next: {next steps from §4.4 slide 8}.
```

---

## 5. If something goes wrong

| Symptom | What to do |
|---|---|
| `TABLE_OR_VIEW_NOT_FOUND` | Check the name with `SHOW TABLES IN abhi_bi_platform_prod.ga LIKE 'fwa_g*'`; fix the name only (R1). |
| `UNRESOLVED_COLUMN` | `DESCRIBE` the table, use the real column name, log the change. If the column does not exist at all, stop and report. |
| `CAST_INVALID_INPUT` / ANSI errors | Do not switch ANSI off. Report the cell, column and message. |
| S07 prints `S07 skipped` | Note the error text; continue; drop slide 6. |
| xgboost import error in S08 | Report; skip S08 and S09 and present slides 1–6 with the PARTIAL tone. |
| Numbers look odd (e.g. every O/E ≈ 1.00 exactly, or test pool tiny) | Stop; send the S02 and S03 outputs to Risheek. |

---

## 6. Hand-back template (`fwa_g_story_handback_<YYYYMMDD>.md`, aggregates only)

```
# fwa_g story hand-back — <date>
## 1. Run summary
- Notebooks run: 20 (F00–F04), 21 (S00–S10b); cluster; start–end time
- Changes made (R1 log): cell · old → new · why   (or "none")
- Stop conditions hit: none / which
## 2. Notebook 20 checks
- F01-CHK table 1 (paste)
- House / channel seller codes: code · sub_channel · claim-linked terms (paste table 2)
- business_type values and is_new_business (paste table 3)
- F02-CHK (paste) · F03-CHK (paste) · F04 (paste)
## 3. Notebook 21 outputs
- S02: labelled claims, test pool size and positive share; label source table
- S08: train / val / test sizes and positive shares
- Paste the full S10b printed block (numbers JSON + tables)
## 4. Story
- Verdict (word for word)
- The one-pager as filled (§4.6)
- Which storyline (§4.3) and which slides were dropped, and why
## 5. Problems / questions
```
Do **not** include: claim numbers, member codes, policy numbers, person names, or the `fwa_g_story_graph_caught_internal` table.

---

## 7. What Risheek and Claude do with it
The hand-back decides the next build: v2 XGBoost with the graph features that showed signal, then the GNN (target Thu 10 Dec) only if the verdict is GO or PARTIAL with a v2 gain. The relations with signal in S04 / S05 become the GNN's edge types; hubs stay removed; the within-hospital AUC check runs on every model.
