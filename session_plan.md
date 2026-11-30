# Session plan — building the demo

Created: 30 Nov 2026 (Session 4). Read `00_BIBLE.md` first.

The build is split into **six blocks (B1–B6)**. One block ≈ one working session. Each block lists what to **read**, the **tasks**, the **outputs**, and **"Done when"** checks. Don't start a block until the previous block's checks pass.

```
B1 Synthetic data ─► B2 Clean + graph ─► B3 Insights ─► B4 Static HTML (meeting) ─► B5 Streamlit app ─► B6 Rehearsal
                                                          └──────── minimum viable demo ────────┘
```

**Minimum viable demo (if time is short):** B1 → B2 → B3 → B4, then a 15-minute dry run from B6. B5 is optional for the meeting because the office laptop can only open HTML.

---

## B1 · Synthetic data generator

**Goal:** three CSVs with our real column names, ~20k policies, realistic background behaviour and the planted scenarios, reproducible from one command.

**Read:** bible §4–§8 · `docs/01` §4 (planted scenarios) · `docs/02` §3 (field list) · `config/graph_schema_v0.yaml` (column names).

**Tasks**
1. **Setup.** Create the folders from bible §7, `requirements.txt`, `config/settings.yaml` (data/output paths, seed = 42) and `config/synthetic.yaml` (all sizes and scenario parameters below, so nothing is hard-coded).
2. **ICD master.** `pip install simple-icd-10` and check its API in a quick test. Build a subset of ~15 chapters / ~60 level2 codes. It must include the chronic families E10–E14 (diabetes), I10–I15 (hypertension) and E78 (lipids), plus common inpatient conditions. Columns: `icd_chapter`, `icd_block`, `icd_level1`, `icd_level2` (no dot, e.g. `K603`) and a `_desc` column for each. **Fallback** if the package doesn't install or behaves differently: a hand-made CSV that the user checks against the WHO ICD-10 browser. Don't type codes from memory without that check.
3. **Sourcing hierarchy and intermediaries.**
   - Agency: ZM → RM → AM → BM (branch) → SM (`current_rm_name`) → agent.
   - Axis BB / HDFC BB / Private Bank: RM (as RSM) → AM (as ASM) → SM → agent (D23).
   - Default sizes: ~90 agency branches, ~750 intermediaries in total. Person names from Faker (`en_IN`).
4. **Policies and members** → `policy_member_table` (one row per policy × member) and `sourcing_table` (one row per policy).
   - 1–6 members per policy (mean ≈ 2.2 → ~44k members).
   - **Member-level** chronic / diabetes / hypertension / hyperlipidemia indicators (D18).
   - SI bucket, max age, PED count, product / plan / variant, business type (fresh / renewal / port), zone / state / city, PA rider, auto-debit.
   - Premium driven by SI, age and members.
5. **Hospitals** (embedded on claim rows, A7): ~250 hospitals across ~10 cities. `rohinicode` fill ≈ 85%, `hospital_code` fill ≈ 40% (the feature list says low fill rate), ~5% hospital-name spelling variants so entity resolution has something to do.
6. **Claims** → `claim_table`. Defaults: ~6,000 parent claims + ~1,500 extension claims.
   - `doa` after issue date; LOS by ICD; claimed amount by ICD × city × hospital tier; intimation date; TPA; bank name; `patient_age` consistent with the member.
   - Outcome: settled / repudiated / denied / open, with the matching `post_decision` dates.
   - **`incurred_amount`** (A1): settled ≈ claimed × U(0.65, 1.0); repudiated/denied = 0; open = reserve.
   - **Claim ids (D13):** parent `C` + 7 digits; children `<digits>/<n>`, with occasional gaps in n.
7. **Plant scenarios** (D24), each parameterised in `synthetic.yaml`:
   1. Agent–hospital nexus: one agency agent; fresh policies; many claims ≤ 60 days, mostly at one hospital; lift ≈ 8×. This also lifts their BM's and AM's ECR.
   2. Expensive hospital: one hospital × one ICD block, median claimed ≈ 2× city peers, normal LOS.
   3. Possible non-disclosure: ~20–40 claims in E10–E14 / I10–I15 within 45 days of issue where the **member's** indicator = 0.
   4. Extension chains: ~10 episodes with 4–6 extensions and escalating amounts.
   5. Hierarchy ambiguity: 2 names that map to more than one boss.

   Write the planted ids to `data/synthetic/_planted_truth.json`.
8. **Sanity report** (printed and saved to `outputs/b1_sanity.txt`): row counts vs config, fill rates, claim frequency, median claimed and incurred, overall ICR, ECR-90 by business type, extension rate, and the raw statistic for each planted scenario.

**Outputs:** `src/generate/*.py`, `config/settings.yaml`, `config/synthetic.yaml`, `requirements.txt`, `data/synthetic/*.csv`, `_planted_truth.json`, `outputs/b1_sanity.txt`.

**Done when**
- [ ] `python -m src.generate.make_data` runs from a clean folder in < 2 minutes and is identical on re-run (seed).
- [ ] Row counts are within ±10% of config.
- [ ] Planted raw stats hit their targets (lift ≈ 8×, cost ≈ 2×, chains of 4–6, etc.).
- [ ] Background looks normal: overall ICR and ECR-90 are in a plausible range (the user sanity-checks them), and no planted entity is top-1 on raw volume alone (it has to be *found*).
- [ ] Every `[ASSUMPTION]` used is listed in bible §6.

---

## B2 · Cleaning + config-driven graph builder

**Goal:** one function that turns the three tables + YAML into a NetworkX graph, with cleaning that will also work on real data.

**Read:** bible §5–§6 · `docs/02` §2–§4 · `config/graph_schema_v0.yaml`.

**Tasks**
1. **`src/clean/`** (pure functions, each with a few example checks):
   - `parse_claim_id` → (base digits, extension no, is_child, parent_claim_id). Handles `C1009882`, `1009882/3`, stray spaces and lower-case `c`. Orphan children (parent missing) are kept and flagged.
   - `normalise_name` for hierarchy people (D14).
   - `hospital_key` using the priority `rohinicode` → `hospital_code` → normalised name + pincode (D4).
   - `check_icd_format` for the D22 patterns.
2. **Update the YAML to v0.1:**
   - member-level indicators on `Member` (D18);
   - `incurred_amount` tagged `post_decision` (D12);
   - `SalesPerson` key = (role, name) with per-channel role chains (D14, D23);
   - supervisor and `advisor_code` as Intermediary properties (A4, D20);
   - drop "target columns" (D21).
   - column names from the photos (A22): `finalclosure_date` → `finalclosuredate_date`; add `policy_issue_date` and `zone` (sourcing table) and `incurred_amount` (claim).
3. **`src/graph/build.py`:** read YAML + cleaned tables → `nx.MultiDiGraph` (node id `"Type:key"`, attributes `ntype` / `etype`). Add the derived claim fields: `los_days`, `days_since_inception`, `intimation_lag_days`, `early_30/90/180`.
4. **Projection:** `AGENT_HOSPITAL` edges weighted by claim count and claimed sum (needed for the agent story).
5. **Helpers:** `ego_graph(node, hops)`, `sourcing_chain(policy)` (walk up to ZM / top), `hierarchy_ambiguities()` (SalesPersons with more than one `REPORTS_TO` out-edge).
6. **Graph checks:**
   - counts per node and edge type;
   - every claim has Policy, Member, Hospital and ICD edges;
   - `COVERS` degree = `total_members`;
   - every `EXTENSION_OF` target exists or is flagged as an orphan.

   Save `outputs/graph.pkl` and `outputs/b2_graph_summary.txt`.
7. **Small doc edits:** mark the `docs/01` §8 open questions as answered (pointing to bible §5) and fix `docs/02` §3.1 (indicators are member-level).

**Outputs:** `src/clean/*.py`, `src/graph/*.py`, `config/graph_schema_v0.yaml` (v0.1), `outputs/graph.pkl`, `outputs/b2_graph_summary.txt`.

**Done when**
- [ ] The build runs in < 1 minute for ~20k policies (~75k nodes).
- [ ] All graph checks pass.
- [ ] The planted agent's 2-hop ego-graph prints sensible counts, and its sourcing chain walks to the top.
- [ ] `hierarchy_ambiguities()` returns exactly the 2 planted names (checked in `src/checks/`).

---

## B3 · Insights: metrics, peer benchmarks, red flags

**Goal:** the tables and numbers every screen will show, plus proof that the planted stories are *found* without using the truth file.

**Read:** `docs/03` §2–§3 · bible §3 rules 7–8.

**Tasks**
1. **Metrics** (`src/insights/metrics.py`): claim frequency, **ICR**, claimed loss ratio, ECR-30/90/180 by business type, extension rate and escalation, LOS z-score per ICD block, intimation lag.
2. **Hierarchy roll-ups:** pandas groupby along the path channel → … → agent, giving policies, premium, claims, ICR and ECR-90 per node, plus each node vs its siblings (median).
3. **Agent–hospital lift**, with shrinkage toward 1 and a minimum volume.
4. **Hospital 360 tables:**
   - cost index per ICD block vs city peers (≥ 10 claims per cell);
   - LOS profile;
   - claimed-vs-incurred gap (deduction %);
   - which agents and branches feed the hospital.
5. **Claim-level red flags** (simple rules; the count of flags is the "signal score", no model):
   - early claim (by business type);
   - possible non-disclosure (chronic ICD family within N days and the **member** indicator = 0);
   - hospital cost index high for this block;
   - agent–hospital lift high;
   - LOS outlier;
   - long extension chain.
6. **Card builders** (plain dict / DataFrame outputs the HTML and app will reuse):
   - `policy_card(policy)`, `agent_card(agent)`, `claim_360(claim)`, `hospital_360(hospital)`;
   - a data-quality panel: hierarchy ambiguities, orphan child claims, hospital-key fill.
7. **Validation** (`src/checks/validate_planted.py`, the only reader of the truth file):
   - planted agent in the top 3 by lift (with the minimum volume);
   - planted hospital in the top 3 cost index for its block;
   - ≥ 80% of planted non-disclosure claims flagged;
   - planted chains in the top 10 by extension count;
   - both ambiguous names found.

**Outputs:** `src/insights/*.py`, `src/checks/validate_planted.py`, `outputs/tables/*.csv`, `outputs/b3_validation.txt`.

**Done when**
- [ ] All validation checks pass.
- [ ] `grep _planted_truth src/insights src/export app` finds nothing.
- [ ] The example stories in `docs/03` §3.1 / §3.2 can be written from the actual output numbers. Write them into `outputs/b3_stories.md`; B4 and B6 use these real numbers, not the placeholder numbers in the docs.

---

## B4 · Static HTML (the meeting deliverable)

**Goal:** one self-contained `outputs/demo_static.html` that opens on the office laptop with no internet and walks through the storyline.

**Read:** `docs/01` §4 (storyline), §6–§7 (roadmap, asks) · `docs/02` §5.1 (how it grows) · `outputs/b3_stories.md`.

**Tasks**
1. **`src/export/build_static_html.py`:** a single HTML page with simple tabs or sections (plain HTML/CSS/JS). Plotly JS embedded **once, inline**; pyvis graphs with `cdn_resources="in_line"`. **No CDN links.**
2. **Sections, in storyline order:**
   1. Problem: three table previews.
   2. The graph: schema picture (inline SVG or pyvis of the schema) and node/edge counts.
   3. Hierarchy explorer: Plotly treemap channel → … → agent, coloured by ECR-90 (toggle ICR); stays clickable offline.
   4. Agent story: the planted agent's ego-graph, book metrics and lift table.
   5. Claim 360: 2–3 pre-selected claims (planted and normal) with all panels.
   6. Hospital 360: cost index bars vs city peers.
   7. Data quality: hierarchy ambiguity, orphan children, hospital-key fill.
   8. How it grows: the table from `docs/02` §5.1.
   9. Roadmap and asks: `docs/01` §6–§7.
3. A "synthetic data" banner on every section.
4. **`notebooks/run_all.py`** in Databricks source format (`# Databricks notebook source`, `# COMMAND ----------` cells): generate → clean → graph → insights → HTML. It must run end-to-end in a notebook with only pip installs.

**Outputs:** `src/export/*.py`, `notebooks/run_all.py`, `outputs/demo_static.html`.

**Done when**
- [ ] Opens in Edge and Chrome **with Wi-Fi off**, and every section renders.
- [ ] The treemap drill-down and ego-graph drag work offline.
- [ ] Numbers match `outputs/tables` and `b3_stories.md`.
- [ ] File size is reasonable (target < 20 MB) and the build takes < 2 minutes.
- [ ] `run_all.py` runs top to bottom (tested locally as a script; on Databricks when possible).

---

## B5 · Interactive Streamlit app (personal laptop)

**Goal:** the same stories, explorable: pick any agent, claim or hospital.

**Read:** `docs/03` §3 · B3 card builders.

**Tasks**
1. `app/Home.py` plus pages:
   - Hierarchy explorer (treemap + sibling comparison bar);
   - Agent story (search → ego-graph via pyvis, book metrics, lift);
   - Claim 360 (claim-id search, including child ids);
   - Hospital 360;
   - Data quality.
2. Reuse only `src/insights` and `src/graph` functions. Cache the graph and tables with `st.cache_data` / `st.cache_resource`.
3. A sidebar with filters: channel, business type, city.

**Outputs:** `app/*`, run instructions in `README.md`.

**Done when**
- [ ] `streamlit run app/Home.py` works from a fresh virtual environment using `requirements.txt` (+ streamlit).
- [ ] Each page responds in < 3 s.
- [ ] Searching a child id like `1009882/3` opens its episode.

---

## B6 · Rehearsal and polish

**Goal:** a confident 15-minute demo with correct numbers.

**Read:** `docs/01` §4, §7 · `outputs/b3_stories.md`.

**Tasks**
1. `docs/06_demo_script.md`: per segment, what to show, what to click, what to say (using real output numbers) and the time.
2. Cross-check every number in the script against the outputs.
3. Prepare answers for likely questions: "Is this real data?", "What's needed from IT/data owners?", "Where does the GNN come in?", "How long to go live on real data?"
4. Dry run with a timer; fix anything that confuses.
5. Copy `demo_static.html` to wherever the office laptop can open it, and test it there.
6. Final handover entry, plus the list of real-data asks (bible §6 assumptions + `docs/01` §7).

**Done when**
- [ ] Dry run ≤ 15 minutes.
- [ ] The HTML has been opened on the office laptop (or an equivalent offline test).
- [ ] The script and outputs agree.
