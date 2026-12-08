# 15 · 360 views: brief for the office AI (run notebook 22, then help write the doc)

**Owner:** Risheek · **Written:** 9 Dec 2026 · **Notebook:** `notebooks/22_360_views.py` (cells FWA-V-00 … V-09)
**Doc to extend:** "FWA Claims Graph — What We Built" (add a new section "360 views"; keep the doc's simple style).

---

## 1. Why this notebook exists (the story in four lines)

1. Notebook 20 built the claims graph and its features. Notebook 21 tested those features against investigator labels.
2. Labels are biased: investigators choose which claims to review, so a "hot" hospital may just be one they already watch. We stopped the label-based analysis (S-cells) and the O/E metric.
3. Notebook 22 builds **label-free 360 views**: each hospital, seller, manager team and branch is compared with **fair peers** (same city, same branch, same sub-channel). Every number is a simple **lift**: "1.8× its peers".
4. Labels are used **once**, at the end, only to show how reviewed claims fall in the flagged groups.

**Wording rule:** outputs are **review signals**, never "fraud" or accusations.

---

## 2. Before running

| Check | What to do |
|---|---|
| Notebook 20 tables exist | `fwa_g_claim_ctx`, `fwa_g_feat_graph_v0` must be current. If not, run notebook 20 first. |
| `CAT` (cell V-00) | `abhi_bi_platform_prod.ga` unless told otherwise. |
| `OUT_DIR` | Leave as `/tmp/views_360_out` (workspace folders are not writable). |
| `VOL_DIR` | **Must be set** to a Unity Catalog volume folder, starting with `/Volumes/` (e.g. `/Volumes/<catalog>/<schema>/<volume>/views_360`). If empty, the notebook still runs but prints **"Add the path"** and skips the copy. Ask Risheek for the path; do not invent one. |
| View period | `VIEW_START 2025-03-01`, `VIEW_END 2026-08-31` (same period as the PMS labels). |
| First-year cohort | Policies starting `2022-01-01` to `2025-08-31` (each has a full year to claim). |

Run all cells top to bottom on cluster_1. The copy uses `dbutils.fs.cp(f"file:{OUT_DIR}", VOL_DIR, recurse=True)`.

**Stop and report (do not "fix" silently) if:**
- V-01a fails on a join or a missing column (report the exact error and column name).
- The data-quality gate (V-01b) fails for `icd_block` **and** `icd_level1` (no diagnosis lenses can run).
- The warning "member city matches hospital city on < 30% of claims" appears: send the top-20 city pairs table printed below it (city names only) so we can extend `CITY_ALIASES`.
- Any `note: table … not saved` line appears.

---

## 3. Data-quality gate (V-01b): read this first

A lens runs **only if every input it needs is ≥ 70 % valid** (non-null, positive, sensible). The gate table lists each input with its fill %. Lenses whose inputs fail are skipped automatically; the report says so.

| Input | Valid means | Used by |
|---|---|---|
| claimed_amount | final-bill claimed amount > 0 | bill index, S2 |
| approved_amount | approved > 0 and ≤ claimed | deduction lens only |
| approved_filled_info | INFO only, not a gate (rejected claims carry 0) | — |
| dates_los | discharge ≥ admission | stay index, S3 |
| icd_level1 | valid 3-character code after cleaning | S9 chronic, fallback diagnosis group |
| icd_block | filled | diagnosis group (preferred) |
| hospital_city / member_city | filled (aliases applied: gurgaon→gurugram, bangalore→bengaluru, bombay→mumbai, calcutta→kolkata, madras→chennai, new delhi→delhi) | all same-city lenses, out-of-city, funnelling |
| business_type | New / Renewal / Roll Over | new-business share, S1, first-year rate |
| term_start | policy start found, claim on/after it | early claims, S1, S9 |
| seller_code, branch | filled for claims with a policy | seller / branch views |
| health_record | member has a health record for the policy | S9 |
| member_history | earlier-claims count available | S7 |

**Expected:** `approved_amount` may fail the strict rule because rejected and pending claims carry 0. If it fails, the deduction lens is skipped; say so in the doc ("deduction view skipped: approved amount valid on X % of claims").

---

## 4. What each view computes (plain words, for the doc)

**Lift** = entity's rate ÷ peers' rate. 1.0 = like its peers.
**Adjusted lift** = (count + 1) ÷ (expected count + 1). Stops a "5 out of 5" from topping the list.

### Hospital 360 (V-02): peers = hospitals in the **same city**
| Lens | Question it answers | Red when |
|---|---|---|
| New-business share | Are its patients mostly on brand-new policies? | adjusted lift ≥ 1.5, ≥ 20 claims |
| Early claims | Do claims come within 90 days of policy start? | adjusted lift ≥ 1.5 |
| Diagnosis mix | Too many claims of one diagnosis group vs the city? | adjusted lift ≥ 2.0, cell ≥ 10 claims |
| Bill index (claimed amount) | Median bill vs city median, **same diagnosis group** | ≥ 1.5× |
| Stay index | Median stay vs city median, same diagnosis group | ≥ 1.5× |
| Growth | Last 6 months vs previous 6, divided by the city's own growth | ≥ 2.0× |
| Deduction (paid claims only) | How much is cut from its bills vs city median | ≥ +10 points (only if the gate passes) |
| Top-seller share | Share of its claims from one seller | information only |

The 4 platform codes (aggregators) are listed but **never** marked red.

### Seller 360 (V-03): peers = same **branch** AND same **sub-channel** (both in one table)
House / channel codes are excluded (they are channels, not people).
| Lens | Meaning | Red when |
|---|---|---|
| First-year claim rate | Of the new-business policies this seller sold, % with a cashless claim within 365 days of start. Denominator = all policies sold (from `fwa_g_seller_exposure`), not only claimed ones. | ≥ 30 policies sold AND adjusted lift ≥ 1.5 vs **both** branch and sub-channel |
| Early claims | Share of their customers' claims within 90 days | ≥ 1.5 vs both |
| Out-of-city treatment | Share treated outside the member's city (current address) | ≥ 1.5 vs both |
| Funnelling (seller → hospital, same city) | Seller's share of city claims going to hospital H ÷ H's normal share of that city. Eligible pairs: ≥ 10 seller claims in the city, ≥ 5 at H. **Top 1 % of eligible pairs are flagged.** | in the top 1 % |

### Manager roll-up (V-04)
Each seller is mapped to the first manager above them (h1, today's hierarchy). Team rates vs the same channel sheet: % red sellers, first-year claim rate, early-claim share. Red when a team of ≥ 5 sellers has adjusted lift ≥ 1.5 on any of these.

### Branch 360 (V-05): peers = branches of the **same sub-channel**
Early claims, out-of-city, share of claims at red hospitals, first-year claim rate (all sellers of the branch, house codes included), plus **branch × diagnosis group: mix lift AND bill (claimed-amount) index** vs the sub-channel. Top 3 hospitals per branch shown.

### Claim 360 (V-06): nine yes/no signals (a signal runs only if its inputs passed the gate)
| # | Signal | Status |
|---|---|---|
| S1 | Early claim (≤ 90 days) on a new or port policy | on |
| S2 | Bill ≥ 1.5× city median for its diagnosis group | on |
| S3 | Stay ≥ 2× city median and ≥ 3 days longer | on |
| S4 | Same member + hospital + admission date (same stay) | **on hold** (child-claim check pending) |
| S5 | Hospital has a red lens | on |
| S6 | Seller → hospital pair in the top 1 % funnelling | on |
| S7 | Member had ≥ 3 claims in the year before | on |
| S8 | Treated outside the member's city | on |
| S9 | Chronic diagnosis within 90 days of start, none declared at the first health record | on |

Signal score = how many signals a claim trips (0 … 4+). The claim-level table (`fwa_g_360_claim_signals_internal`) has claim numbers: **internal only, never copied into the doc or the hand-back.**

Chronic list v1 (ICD-10, 3-character): diabetes E10–E14; hypertension I10–I15; ischaemic heart I20–I25; AF I48; heart failure I50; stroke I60–I69; CKD N18; COPD J41–J44; asthma J45; cholesterol E78; thyroid E00–E07; obesity E66; liver K70, K73, K74; hepatitis B18; cancer C00–C97; epilepsy G40; Parkinson's G20; dementia G30, F00–F03; RA M05–M06; OA M15–M19; depression F32–F33; schizophrenia F20; HIV B20–B24. Sources: AHRQ Chronic Condition Indicator Refined (CCIR), CMS Chronic Conditions Warehouse (30 conditions), IRDAI pre-existing disease examples. Version 1, to be reviewed with the medical team.

### Discrepancy check (V-07): the only place labels appear
For each view, flagged group vs everyone else, same view period:
claims · % reviewed · reviewed · discrepant · **% of reviewed found discrepant** · share of all claims · **share of all discrepant findings**.
Includes the **top-1 % funnelling pairs** row ("these pairs hold X % of claims but Y % of discrepant findings"), red hospitals / sellers / manager teams / branches, signal score 0 … 4+, and each single signal.

**How to read it honestly:** if a flagged group was reviewed much more often (% reviewed), part of any gap is reviewer attention, not behaviour. Always show both columns side by side.

---

## 5. Outputs

**Tables** (`CAT.fwa_g_360_*`): `dq_gate`, `hospital`, `hospital_dx`, `seller`, `seller_pairs`, `manager`, `branch`, `branch_dx`, `claim_signals_summary`, `claim_score_summary`, `discrepancy_check`, `claim_signals_internal` (internal).
**Files** (`OUT_DIR`, copied to `VOL_DIR`): `fwa_360_views_<date>.html` (self-contained report), `v02_hospital_bills.png`, `v05_branch_first_year.png`, `v06_signals.png`, `v07_discrepancy_check.png`, `views_360_numbers.json`.

---

## 6. Hand-back to Claude (paste the V-09 printout)

Rule 6 applies: **aggregates only.** Allowed: counts, %, lifts, hospital codes and names, seller / manager / branch codes, branch names, city names. **Not allowed:** claim numbers, member codes, policy numbers, person names. V-09 already prints only allowed fields: paste it as is, plus the gate table and any stop-condition output from section 2.

---

## 7. Helping Risheek extend the doc "FWA Claims Graph — What We Built"

Add one new section, **"360 views: where to look first"**, after the existing feature sections. Keep the doc's style: short sentences, one table per idea, no jargon. Suggested layout:

1. **One-line idea:** "Each hospital, seller, team and branch is compared with fair peers. A number above 1 means 'more than its peers'."
2. **Data-quality gate:** the gate table (input · fill % · passes). One line on any skipped lens.
3. **Hospital 360:** how many hospitals, how many red, the claim share at red hospitals; the bill-index chart; top 10 red hospitals (code, name, city, red lenses).
4. **Seller 360 and managers:** sellers checked, red sellers by lens; funnelling top 1 % (count, cut-off lift); manager teams red.
5. **Branch 360:** branches red; the first-year chart; branch × diagnosis cells with high bill index.
6. **Claim 360:** the nine signals table (claims per month each), signal score distribution.
7. **Does it line up with reviews?** The discrepancy-check table, with the % reviewed caveat in one sentence.
8. **What is on hold:** same-stay signal (child-claim check), loss ratio / premium, deduction if the gate failed.

**Rules for the doc:**
- Use only numbers from the hand-back or the HTML report. If a number is missing, write `[to fill from run]`. Never estimate.
- The notebook was tested on **synthetic** data only (to prove it runs). Synthetic numbers must never appear in the doc.
- Say "review signal", "flagged", "red lens"; never "fraud hospital" or "fraudulent seller".
- Caveats to state once: hierarchy = today's mapping; city = member's current address; first-year rate counts cashless claims only; labels are biased by who gets reviewed.
