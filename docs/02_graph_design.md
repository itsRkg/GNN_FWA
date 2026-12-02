# 02 · Graph design: where every feature goes, and how the graph grows

Status: **brainstorm v0** (30 Nov 2026). Built from the feature lists we have today (policy, claim, sourcing). Nothing here is final. Items marked **[ASSUMPTION]** must be confirmed with the data owners.

> **Superseded points (1 Dec 2026; the bible and `config/graph_schema_v0.yaml` v0.1 win):** no `Intermediary` / `Partner` node types: the agent is a `SalesPerson` (role Agent, key `agent_code`) and `SOURCED` goes SalesPerson → Policy (D2); `n_ped_members` → member-level `ped_flag` (A14); `incurred_amount` exists, so the loss ratio uses incurred (D12, D27); "target columns" are ignored (D21); column names `finalclosuredate_date`, `policy_issue_date`, `zone` (A22).

---

## 1. The mental model: entities, events, attributes

Every column in our data is one of three things:

| Kind | Meaning | Examples in our data | Graph form |
|---|---|---|---|
| **Entity** | Something that persists and is shared by many records | Member, hospital, agent, branch manager, ICD code, channel | **Node** |
| **Event** | Something that *happens at a time* and connects entities | Policy issuance, claim intimation, hospitalisation (DOA→DOD), extension (child) claim, claim decision/closure | **Node with timestamps** (Policy, Claim) |
| **Attribute** | A measurement or description of one entity/event | SI bucket, claimed amount, diabetes indicator, patient age | **Property** on a node (or edge) |

Why events become nodes, not edges: a claim carries its own data (amount, dates, ICD, status) and links to *four or more* things (policy, member, hospital, ICD, parent claim). An edge can only connect two.

### The event timeline we can reconstruct today

```
Policy issued ──► (waiting periods) ──► Claim intimated ──► Admitted (DOA) ──► Discharged (DOD)
   issue_date                         intimation_date        doa                 dod
                                                │
                                                ├─► Extension / child claims (same episode)
                                                └─► Decision: denial_date / repudiation_date ──► last action ──► final closure
```

From these timestamps we derive the most useful FWA signals without any model:
- `days_since_inception = doa − policy.issue_date` → early-claim flags (≤30 / ≤90 / ≤180 days)
- `los_days = dod − doa` → length-of-stay outliers per ICD
- `intimation_lag = intimation_date − doa` → late intimation (negative = intimated before admission, i.e. planned)
- `n_extensions`, `cumulative_claimed` per episode

### Which fields are known *when*? (the "available-at" tag)

This matters both for live utilities and for any future model, which must only use what was known at the time.

| Tag | When known | Fields |
|---|---|---|
| `at_issuance` | When the policy is sourced | All policy + sourcing fields |
| `at_intimation` | When a claim hits the system | claim id, intimation date, claimed amount, ICD levels, procedure description, hospital fields, DOA, DOD (if reimbursement), bank name, TPA, patient age, ROHINI, pincode |
| `post_decision` | Only after adjudication | repudiation_date, denial_date, lastaction_date, finalclosure_date |

`post_decision` fields are **never** inputs for scoring a new claim. They are outcomes: useful for evaluation and as *weak* labels later (a repudiation is not proof of fraud — it may be non-disclosure, a waiting period or an exclusion).

---

## 2. Decision rules: node, property or edge?

Apply in order:

1. **Shared identifier you want to traverse or roll up through → node.** e.g. `agent_code`, hospital (ROHINI), ICD code, branch, hierarchy person, channel.
2. **Describes one record → property** of that record's node. e.g. `claimed_amount`, `si_bucket`, `diabetes_indicator`.
3. **Describes the relationship itself → edge property.** e.g. member's relationship on the policy (self/spouse/child), the date an agent sourced a policy.
4. **Low-cardinality categories stay properties.** Making `customer_zone` or `gender` a node creates a "super-hub" linking lakhs of records — every path goes through it and tells you nothing. Filter and group by properties instead.
   - Exception: the **top of a hierarchy** (channel, sub-channel) is a node because it is the root of a roll-up tree.
5. **Messy free text gets normalised before it becomes a key.** `hospital_name` only becomes a hospital key *after* entity resolution (ROHINI → hospital code → normalised name + pincode).
6. **Derived features are computed properties,** versioned and recomputed in batch. They never come from source systems directly.
7. **Outcome fields are properties tagged `post_decision`** (see above).

---

## 3. Where each feature goes (v0 placement)

### 3.1 Policy-level features

| Field | Placement | Notes |
|---|---|---|
| Policy number | `Policy` node key | |
| Member ID | `Member` node key; edge `Policy -[COVERS]-> Member` | One policy, many members |
| Issue date | `Policy.issue_date` | Event time; anchor for early-claim logic |
| Total members | `Policy.total_members` | Also equals `COVERS` degree (consistency check) |
| Chronic / diabetes / hypertension / hyperlipidemia indicators | `Member` properties | **Member-level** (D18, confirmed 30 Nov 2026). Policy-level "any member" flag (`any_chronic`) is derived |
| Number of PED members | `Policy.n_ped_members` | |
| Customer zone, state, city | `Policy` properties | Customer geography, *not* sales hierarchy |
| SI bucket | `Policy.si_bucket` | |
| Maximum age | `Policy.max_age` | |
| PA rider indicator, auto-debit indicator | `Policy` properties | |
| Product, plan, variant | `Policy` properties | Low cardinality → property (v0). Can become a `Product` node later if needed |
| Business type (fresh / renewal / ported) | `Policy.business_type` | Very important for early-claim interpretation |
| Premium / GWP | `Policy.premium` | |
| Distribution channel | via sourcing chain (see 3.2) | Kept as a property too, for filters |
| "Target columns" | **[OPEN]** | Meaning unknown — ask the data owner |

### 3.2 Sourcing / hierarchy features

| Field | Placement | Notes |
|---|---|---|
| new_channel, sub_channel | `Channel` nodes (`level = channel / sub_channel`), `SubChannel -[PART_OF]-> Channel` | Roots of the roll-up tree |
| business_category | `Policy` property | Overlaps with channel; keep for filters |
| zonal_manager, regional_manager, area_manager (+code), branch_manager | `SalesPerson` nodes with `role` = ZM / RM / AM / BM; `REPORTS_TO` edges | **One generic node type for all levels** (see 4.2) |
| branch_name, branch_code | `Branch` node; `SalesPerson(BM) -[MANAGES]-> Branch` | |
| current_rm_name/code, current_supervisor_name/code | `SalesPerson` nodes (role = SM/RM-supervisor) | "current_" = **today's mapping**, not the mapping at issuance (see 4.3) |
| agent_code, agent_name, advisor_code, fls_name | `Intermediary` node (`type` = agent / advisor / broker / FLS), key = agent_code | Check agent_code vs advisor_code overlap before merging |
| agency_partner_code/name | `Intermediary` node (`type = partner`), `Intermediary -[UNDER_PARTNER]-> Partner` | |
| noc_policy_issue_date | Date on the `SOURCED` edge | Duplicates issue date; keep one |

Names without codes (ZM, RM, BM have names only in the list) are **unsafe keys**: two people can share a name. Ask for employee codes.

### 3.3 Claim-level features

| Field | Placement | Notes |
|---|---|---|
| Claim id | `Claim` node key | |
| Policy number + member id on the claim | Edges `Claim -[UNDER_POLICY]-> Policy`, `Claim -[FOR_MEMBER]-> Member` | **[ASSUMPTION]** the claim table carries these. Without them there is no graph |
| Parent claim id (child / extension) | `Claim -[EXTENSION_OF]-> Claim` | **[ASSUMPTION]** a parent-id field exists |
| Intimation date, DOA, DOD | `Claim` properties | Derive LOS, days since inception, intimation lag |
| Claimed amount | `Claim.claimed_amount` | No paid/approved amount yet → we use **claimed** loss ratio |
| ICD chapter / block / level1 / level2 | `ICD` nodes in a tree (`ICD -[PARENT]-> ICD`); `Claim -[HAS_DIAGNOSIS]-> ICD` at the most specific level present | One tree gives roll-ups at any level for free |
| Procedure description | `Claim.procedure_text` (v0) | Later: normalise to a `Procedure` node |
| Hospital name, code, ROHINI, city, state, pincode | `Hospital` node; key = ROHINI → hospital_code → normalised(name + pincode) | Hospital code has a low fill rate, so entity resolution is needed |
| Bank name | `Claim.payout_bank_name` | Bank *name*, not account → **no** ring signal |
| TPA name | `Claim.tpa_name` (v0) | ~tens of values. Candidate `TPA` node later (TPA × hospital views) |
| Patient age | `Claim.patient_age` | Cross-check against the member's age |
| Repudiation / denial / last action / final closure dates | `Claim` properties tagged `post_decision` | Derived `claim_status`; weak labels later |

---

## 4. Schema v0

### 4.1 Diagram

```mermaid
graph LR
  CH[Channel / SubChannel] -->|CONTAINS| SP[SalesPerson<br/>role: ZM/RM/AM/BM/SM]
  SP -->|REPORTS_TO| SP
  SP -->|MANAGES| BR[Branch]
  SP -->|SUPERVISES| IN[Intermediary<br/>agent / advisor / partner]
  IN -->|SOURCED date| PO[Policy]
  PO -->|COVERS| ME[Member]
  CL[Claim] -->|UNDER_POLICY| PO
  CL -->|FOR_MEMBER| ME
  CL -->|AT_HOSPITAL| HO[Hospital]
  CL -->|HAS_DIAGNOSIS| ICD[ICD code]
  ICD -->|PARENT| ICD
  CL -->|EXTENSION_OF| CL
```

The diagram simplifies a little. The full v0 schema has **11 node types** (Channel and SubChannel are separate, plus Partner) and **14 edge types**. The machine-readable version is in `config/graph_schema_v0.yaml`.

### 4.2 Why one `SalesPerson` type for all hierarchy levels

The hierarchy differs by channel. For Agency it's ZM → RM → AM → BM → SM/supervisor → agent. For bank channels (e.g. Axis BB, HDFC BB) the roles are RSM / ASM / SM. If every level were its own node type, each new channel or new level would be a schema change. With one `SalesPerson` type plus a `role` property and a `REPORTS_TO` edge:

- any depth, any channel, no schema change;
- "walk up the chain" is one variable-length query: `(agent)<-[:SUPERVISES|REPORTS_TO*]-(boss)`;
- portfolio roll-ups work the same at every level.

### 4.3 Known limitation: the hierarchy is a "current" snapshot

`current_rm_name` / `current_supervisor_*` describe today's reporting lines. If an agent moved branches, all their past policies roll up to the *new* boss. For the demo this is acceptable, but we will state it. The fix in v1 is `valid_from` / `valid_to` dates on `REPORTS_TO` and `SUPERVISES`, which needs HR history.

---

## 5. How the graph grows when new features arrive

The principle that keeps growth cheap: **the graph is a derived view, not the system of record.**
- Raw tables stay the source of truth.
- A generic builder reads `config/graph_schema_v0.yaml` and rebuilds the graph from scratch.
- Adding a column is mostly a **config edit plus a rebuild**, not a code change. We never "migrate" a live graph.

This also sidesteps engine limitations. Some graph products don't support schema evolution at all and require a full reload after any structural change. A rebuildable graph makes that irrelevant.

### 5.1 Six kinds of change and what each costs (rough estimates)

| # | Kind of change | Example | Graph effort | Effect on insights | Effect on a future GNN |
|---|---|---|---|---|---|
| 1 | New **property** on an existing node | Smoker flag on Policy; room category on Claim | Add 1 line to config, rebuild. **Hours** | Shows up on cards/filters immediately; old views unaffected | Feature vector gets wider; retrain, no architecture change |
| 2 | Existing categorical **promoted to a node** | TPA, payout bank account, treating doctor | New node + edge type in config; entity resolution if messy. **Days** | New pivots and paths (TPA × hospital, doctor across hospitals) | New relation type; heterogeneous GNNs (HGT/RGCN) handle it; retrain |
| 3 | New **source table / entity** | Pre-auth requests, bill line items, agent licence master, call-centre logs | New node types, edges and an ingestion job. **1–3 weeks** | New screens (pre-auth vs final bill, bill-head padding) | New node types; retrain |
| 4 | New **derived relation** (no new data) | Agent→Hospital edge weighted by claims; Hospital–Hospital "shared members" | Batch job only. **Days** | Often the biggest insight jump | Can be added as extra edge types |
| 5 | **Time versioning** | Hierarchy history, member moving policies | Add valid_from/to on edges; rebuild. **1–2 weeks** | Correct historical attribution | Enables temporally correct training |
| 6 | **Identifier links** (hashed) | Phone, email, bank account, address | Hashing, entity resolution, privacy approvals. **Weeks** | Unlocks ring / collusion detection | Strongest relational signal |

Rule of thumb: **columns are cheap, new entities are moderate, new identity links are expensive (mostly governance, not code).**

### 5.2 What changes in the GNN when the schema changes

This is the core idea behind *Relational Deep Learning* (Fey et al., 2024): a relational database already *is* a temporal heterogeneous graph. Each table row is a node, each foreign key an edge, each column a node feature. So:
- a new column → a new input feature (handled by per-column encoders),
- a new table → a new node type,
- a new foreign key → a new edge type.

No hand-built flat feature table needs to be rewritten. That's why the graph we build for visualisation today is the same object the model trains on later.

---

## 6. What we can and can't do with today's fields

### Can do now
- Policy 360, claim 360, hospital 360, member claim history
- Sourcing hierarchy roll-ups: policies, premium, claims, **claimed loss ratio**, early-claim ratio, by channel → ZM → … → agent
- **Agent ↔ hospital concentration (lift)**
- Hospital cost benchmarking: median claimed amount per ICD block vs same-city peers
- LOS outliers per ICD block
- **Soft non-disclosure signal**: early claim with a diabetes (E10–E14), hypertension (I10–I15) or lipid (E78) ICD on a policy whose matching indicator = 0
- Extension-claim chains (count, escalation in amount)
- Intimation-lag patterns; TPA × hospital patterns
- ICD-mix shift of a hospital over time

### Partially
- Hospital identity: depends on ROHINI/code fill; fuzzy name + pincode for the rest
- Procedure-level analysis: procedure is free text and needs normalisation

### Can't do yet (needs new data)
- **Ring detection through shared identifiers** — no phone/email/account. Bank *name* is not an account
- Bill-head padding (room rent, pharmacy, …) — no line items
- Doctor-level patterns — no doctor field
- Paid vs claimed gap — no paid/approved amount
- Correct historical hierarchy attribution — "current_" fields only
- Document forgery — out of scope (no documents)

These gaps are the improvement roadmap; see `archive/docs/01_scope_and_demo.md`.
