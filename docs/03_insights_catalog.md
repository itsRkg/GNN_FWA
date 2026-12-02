# 03 · Insights catalog: what the graph can tell us without training a model

Status: **brainstorm v0** (30 Nov 2026).

> **Updated since (bible wins):** `incurred_amount` exists, so the primary metric is **Loss ratio** = Σ incurred ÷ Σ premium (D12, D27); claimed loss ratio is secondary. The early-claim review signal uses 90 days (D27). The thresholds actually used are in `config/insights.yaml`. How these signals become model features: `docs/07`.

The graph is useful *before* any model exists. Every insight below is a query, an aggregation or a standard graph algorithm. None of them need labels. Each insight is tagged with the data it needs (✅ available now, 🟡 partially, ❌ needs new data).

---

## 1. The insight maturity ladder

How the scope grows over time. Each level reuses everything below it.

| Level | Name | What it does | Example | Needs |
|---|---|---|---|---|
| **L0** | Descriptive | Counts, sums, ratios over the graph | Early-claim ratio of a branch | Today's data ✅ |
| **L1** | Peer benchmark | Compare an entity to its peer group | Hospital's cost for an ICD block vs city peers | Today's data ✅ |
| **L2** | Relational | Follow paths and concentrations across entity types | Agent's book concentrated at one hospital | Today's data ✅ |
| **L3** | Structural | Graph algorithms over the whole network | Communities of agents + hospitals sharing patients; centrality outliers | Today's data ✅, stronger with identifiers ❌ |
| **L4** | Learned | Unsupervised / GNN anomaly scores, embeddings, similarity search | "Find hospitals that behave like this one" | Graph + modelling (see `docs/07_model_build_blueprint.md`) |

The demo shows L0–L2 live, L3 as a preview, and L4 as the roadmap.

---

## 2. Core metric definitions

Fixing these early stops every screen from defining them differently.

| Metric | Definition | Notes |
|---|---|---|
| Claim frequency | claims ÷ policies (or ÷ member-years when exposure is available) | |
| **Claimed loss ratio** | Σ claimed amount ÷ Σ premium | Proxy for ICR, since there's no paid amount yet |
| **Early-claim ratio (ECR-k)** | share of claims with `doa − issue_date ≤ k` days, for k = 30 / 90 / 180 | Split by business type (fresh vs renewal vs port) — a renewal claim on day 20 is normal |
| Extension rate | child claims ÷ parent claims; escalation = last ÷ first claimed amount | |
| LOS z-score | (LOS − median LOS for that ICD block) ÷ robust spread | |
| **Hospital cost index** | hospital's median claimed amount for an ICD block ÷ same-city median for that block | Needs a minimum count per cell (e.g. ≥ 10 claims) |
| **Agent–hospital lift** | (agent's claims at H ÷ agent's claims) ÷ (city's claims at H ÷ city's claims) | Lift ≫ 1 with enough volume = concentration. Shrink small counts toward 1 |
| Intimation lag | intimation_date − doa | Planned vs emergency patterns |
| Repudiation / denial rate | decided-negative ÷ decided claims | Outcome metric (post-decision); not fraud by itself |

---

## 3. Insights by lens

### 3.1 Policy 360 / new-policy onboarding

Triggered when a policy is sourced or opened.

| Insight | How (graph op) | Data |
|---|---|---|
| Who sourced it, and the full chain up to ZM, with channel | Walk `SOURCED` ← `SUPERVISES` ← `REPORTS_TO*` | ✅ (current mapping) |
| Sourcing agent's book quality: ECR-90, claimed loss ratio, repudiation rate vs branch peers | Aggregate over the agent's policies → claims; compare to branch | ✅ |
| Agent's top hospitals and their lifts | Agent → policies → claims → hospitals | ✅ |
| Risk profile vs similar policies: SI bucket, max age, PED members, chronic flags | Peer group = product × SI bucket × age band | ✅ |
| Same member seen on other policies (port/renewal history) | `Member` with multiple `COVERS` | 🟡 depends on stable member ids across policies |
| Shared contact details with other policies | Identifier nodes | ❌ needs phone/email/address |

**Example story:** "Policy P-10432 was sourced by Agent A-118 (BM Kolkata-2 → AM East-1 → RM East → ZM East). A-118's book has an ECR-90 of 14% vs a branch median of 3%, and 41% of the book's claims are at Hospital H-07, a lift of 8×."

### 3.2 Claim 360

Triggered when a claim hits the system.

| Panel | Insight | Data |
|---|---|---|
| Timeline | Issue → claim gap; early-claim flag; extensions; earlier claims of the member and the policy | ✅ |
| Clinical | ICD chapter → block → code; LOS vs the norm for that block; patient age vs ICD plausibility | ✅ |
| Cost | Claimed amount vs the distribution for (ICD block × city × hospital); hospital cost index | ✅ |
| Hospital | Hospital volume trend; its ICD mix vs peers; share of its claims from this agent's book | ✅ |
| Sourcing | Agent → … → ZM chain and the agent's book metrics | ✅ |
| Disclosure | ICD in a chronic family (E10–E14, I10–I15, E78) within N days while the policy indicator = 0 → "check disclosure" | ✅ (soft signal) |
| Extensions | Episode amount escalation and the number of child claims | ✅ (if parent id exists) |
| Links | Other claims sharing phone/account/address | ❌ |

**Example story:** "Claim C-88121: admitted 38 days after issue (fresh policy) at H-07 for ICD block E10–E14. The policy's diabetes indicator = 0. Claimed ₹2.4 L, which is 2.1× the Kolkata median for this block. This is the 3rd early claim at H-07 from Agent A-118's book this quarter."

### 3.3 Hospital 360

| Insight | Data |
|---|---|
| Volume and claimed-amount trend; share of early claims | ✅ |
| Cost index per ICD block vs city peers | ✅ |
| ICD-mix shift over time (a sudden jump in one block) | ✅ |
| Concentration: which agents/branches feed this hospital, with lifts | ✅ |
| LOS profile vs peers | ✅ |
| TPA mix | ✅ (as a property) |
| Doctor network | ❌ |

### 3.4 Sourcing hierarchy explorer

| Insight | View | Data |
|---|---|---|
| Portfolio by channel → ZM → RM → AM → BM → agent: policies, premium, claims, loss ratio, ECR | Treemap/sunburst coloured by ECR or loss ratio; drill down | ✅ |
| Peer comparison: each node vs siblings (same parent) | Ranked bar with the median line | ✅ |
| Vintage curves: claims by months since issue, by sourcing cohort | Line chart | ✅ |
| Agent × hospital heatmap of lift | Heatmap | ✅ |
| Channel → zone → hospital → outcome flows | Sankey | ✅ |

### 3.5 Portfolio / medical lens

| Insight | Data |
|---|---|
| ICD chapter and block mix by product, SI bucket and age band | ✅ |
| Chronic-indicator consistency vs claimed ICDs (portfolio level) | ✅ |
| Seasonal patterns (e.g. fever/vector-borne chapters) by city | ✅ |

---

## 4. Graph algorithms we can run without training (L3)

| Algorithm | On which graph | What it surfaces |
|---|---|---|
| Ego-network (k hops) | Full graph | The visual story around any node |
| Shortest path | Full graph | "How is agent A connected to hospital H?" |
| Weighted degree / PageRank | Agent–hospital projection | Agents or hospitals central to unusual flows |
| Community detection (Louvain/Leiden) | Agent–hospital projection weighted by claims | Tight clusters of agents + hospitals |
| Connected components | Identifier links | Rings — **needs identifiers ❌** |
| Bipartite dense-block search | Agent × hospital or member × hospital | Unusually dense blocks in short time windows |

---

## 5. How the insight scope grows

| When we add… | New insights unlocked |
|---|---|
| Paid / approved amount | True ICR; claimed-vs-paid gap by hospital |
| Hierarchy history | Correct historical attribution; manager-change effects |
| Bill line items | Bill-head padding (room rent, pharmacy, consumables) vs peers |
| Doctor id | Doctor across many hospitals; doctor–agent links |
| Pre-auth data | Pre-auth vs final bill escalation |
| Hashed phone / email / bank account / address | Ring and collusion detection; shared-contact alerts at onboarding |
| Investigator outcomes | Feedback loop → PU / weak-supervision models (L4) |
