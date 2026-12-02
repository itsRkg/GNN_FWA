# 04 · Modelling path: where the GNN comes in

Status: **brainstorm v0** (30 Nov 2026). Detailed literature and model design: `../plan.md`.

## 1. The ladder: simple first, GNN when it earns its place

| Step | Technique | Training? | What it adds | When |
|---|---|---|---|---|
| 1 | **Red-flag rules** (RFIs) as graph queries | No | Encodes what investigators already know; transparent | Demo / Phase 1 |
| 2 | **Peer statistics** (z-scores, cost index, lift) | No | "Unusual vs comparable entities" | Demo / Phase 1 |
| 3 | **Graph algorithms** (communities, centrality, dense blocks) | No | Relational and group patterns | Phase 2 |
| 4 | **Unsupervised tabular baselines** (Isolation Forest, ECOD) on graph-derived features | Fit, no labels | Combines many weak signals into one score | Phase 2–3 |
| 5 | **Self-supervised heterogeneous GNN** | Yes, no labels | Learns combinations across hops automatically; scores new entities; embeddings for similarity search | Phase 3 |
| 6 | **Weak / PU supervision** | Yes, with weak labels | Uses repudiation/denial outcomes and investigator feedback | Phase 3–4 |

Steps 1–3 also produce the **features and weak labels** for steps 4–6, so nothing is thrown away.

Step 4 is not optional. On labelled graph-anomaly benchmarks, tree ensembles with neighbour-aggregated features often beat specialised GNNs (GADBench, NeurIPS 2023). A GNN must beat this baseline to justify itself.

## 2. Why a GNN at all (what rules can't do)

- **Multi-hop combinations.** A rule sees "early claim" *or* "expensive hospital". A GNN sees "early claim, at a hospital that is expensive for this ICD block, from an agent whose book is concentrated there, in a branch whose ECR is rising" — and learns which combinations are unusual.
- **Scoring new and unseen entities.** A new hospital or agent gets a score from its neighbourhood on day one.
- **Embeddings.** "Show me hospitals/agents that behave like this one" (similarity search) is very useful for investigators.
- **Schema growth for free.** New columns become features, new tables become node types (Relational Deep Learning view; see `02_graph_design.md` §5.2).

## 3. Candidate model tasks for our data

| Task | Level | Label | Business use |
|---|---|---|---|
| Anomaly score for claims, hospitals, agents | Node | None (self-supervised) | Ranked review queues |
| Unusual agent–hospital links | Edge | None (link prediction / plausibility) | Nexus detection |
| **Early-claim propensity at issuance** (claim within 90 days) | Policy node | Observed outcome (not fraud, but well-defined) | Sourcing quality, underwriting checks at onboarding |
| Repudiation/denial propensity | Claim node | Weak label (post-decision) | Triage. **Caution:** repudiation ≠ fraud |
| Hospital/agent similarity | Embedding | None | "Find more like this" |

The early-claim propensity task is attractive: it has a clean, observable label, uses only `at_issuance` fields, and directly serves the sourcing use case.

## 4. What must be true before GNN work starts

1. Graph v1 is built on real data with entity resolution for hospitals and agents.
2. Metric definitions (`03_insights_catalog.md` §2) are agreed with business.
3. Strong non-GNN baselines exist (rules, peer stats, Isolation Forest on graph features).
4. An evaluation protocol exists without labels: planted (synthetic) scenarios, repudiation outcomes as weak proxies, and investigator review of the top-k (see `../plan.md` §5).
5. Leakage guard: only fields tagged `at_issuance` / `at_intimation` are model inputs.

## 5. Tooling path

- Graph build: pandas → NetworkX (demo) → Neo4j (shared exploration) as data grows.
- Model: PyTorch Geometric `HeteroData` exported from the same schema config. RelBench / PyTorch Frame for per-column encoders if we follow the Relational Deep Learning route.
- Unsupervised graph anomaly detection baselines: PyGOD. Tabular: PyOD.
