# 05 · How others have built this (industry and literature)

Status: researched 30 Nov 2026. The GNN/anomaly-detection literature is in `../plan.md` §2; this file covers **graph-based analytics systems in insurance** and **schema design / growth**.

## 1. Industry: graph platforms for insurance fraud and claims

| Who | What they built | Lesson for us | Source |
|---|---|---|---|
| **Zurich Switzerland** | Triages potential fraud cases with data in Neo4j, visualised in Linkurious. Claims are linked to policies, customer information, insured property and payment data. External data (national databases, blacklists, economic data) is added. They were already running rule-based risk scoring before adding the graph. | The graph sits *on top of* rules and adds investigation and visualisation. Exactly our "no model first" path | https://neo4j.com/case-studies/zurich-insurance/ |
| **Fortune 500 insurer (Neo4j + AWS)** | Cloud claims graph: claims and their states, policies, coverage, claimants, service providers and external data. Amazon SQS streams data into the graph in real time; SageMaker is integrated for ML. | Same graph serves real-time updates (our "new policy / new claim arrives") and later ML | https://neo4j.com/customer-stories/fortune-500-insurance-company |
| **Neo4j fraud series** | Recommends a **layered approach**: graph queries added to standard checks at the right point in time (e.g. when a claim is filed) to flag rings in real time | Our onboarding card and claim 360 are those check points | https://neo4j.com/blog/fraud-detection/insurance-fraud-detection-graph-database/ |
| **EY (Neo4j GraphSummit)** | Customer 360 + fraud on one graph; argues graphs suit data whose model "is evolving and not always fixed" | Supports our "schema will grow" design | https://fr.slideshare.net/neo4j/ey-neo4j-graphsummit-dublin-2023pptx |
| **Medical knowledge graph for FWA** (JMIR Med Inform 2020) | Built a medical KG (1.6M nodes, 6.0M edges) and three reasoning rules for inappropriate diagnosis/medication; detected 70% of suspected claims | Clinical plausibility (ICD ↔ procedure ↔ age) is a valid *rule* layer; the ICD tree in our graph is the first step | https://medinform.jmir.org/2020/7/e17653 |
| **Deloitte** (ICD graph embeddings) | node2vec on a claims graph linked to the diagnosis-code hierarchy; on 36M claims, graph embeddings outperformed other representations for payment-outlier prediction | Modelling ICD as a **tree of nodes** pays off later for models | (Deloitte AI Institute paper, PDF) |
| **HSTP + Wadhwani AI (Odisha BSKY)** | AI claim fraud detection and adjudication for a public scheme; flags unusually high billing, excessive claims, suspicious patient–provider relationships | Indian precedent; same signal families we list | https://www.hstp.org.in/wp-content/uploads/2025/05/12-AI-Based-Fraud-Detection-in-BSKY.pdf |

## 2. India regulatory and data context

- **IRDAI Insurance Fraud Monitoring Framework Guidelines, 2025** (issued 9 Oct 2025; in force from 1 Apr 2026; replace the 2013 circular). Key points:
  - Each insurer needs a board-approved anti-fraud policy with **Red Flag Indicators (RFIs)** and procedures.
  - Fraud categories include **distribution-channel fraud** and policyholder/claims fraud. Insurers must monitor intermediaries.
  - Mandatory participation in the **IIB Fraud Monitoring Technology Framework**.
  - → Our sourcing-hierarchy lens and RFI-as-graph-query layer map directly onto these requirements. Sources: https://taxguru.in/?p=993181 · https://www.jdsupra.com/legalnews/playbook-to-unlocking-the-power-of-3974372/ · https://www.angelone.in/news/market-updates/irdai-directs-full-spectrum-on-fraud-management-insurers-face-april-26-deadline
- **ROHINI** (Registry of Hospitals in Network of Insurance), run by the Insurance Information Bureau (IIB). ~33,000 unique hospitals at launch; hospitals offering cashless must be registered. → **Use `rohinicode` as the primary Hospital key**; fall back to hospital code, then name + pincode. Source: https://www.gs1india.org/rohini
- **Scale of the problem:**
  - BCG and Medi Assist estimate India's health insurers lose ₹8,000–10,000 crore a year to fraud (as cited by Bajaj General): https://www.bajajgeneralinsurance.com/blog/health-insurance-articles/understanding-what-constitutes-a-fraud-in-health-insurance.html
  - BCG's 2025 FWA report recommends provider and member trust scoring and AI-based anomaly scoring and ICD mapping: https://www.bcg.com/publications/2025/india-rebuilding-trust-combating-fraud-waste-and-abuse-in-indias-health-insurance-ecosystem
- **Investigator practice:** early-duration claims (a serious illness soon after policy start) trigger detailed verification (Times of India, Sep 2026). This supports ECR as a headline metric.

## 3. Schema design and growth

| Topic | Finding | Source |
|---|---|---|
| Relational DB = heterogeneous temporal graph | **Relational Deep Learning** (Fey et al., 2024): one node per table row, edges from primary-foreign keys, GNNs learn across tables without manual feature engineering. Benchmarked on RelBench (30 tasks, 7 databases); in a user study it cut human effort by >90% vs an expert data scientist | https://arxiv.org/abs/2312.04615 · https://neurips.cc/virtual/2024/103139 |
| Features as nodes | **GRAPE** (NeurIPS 2020) models observations and features as two node types in a bipartite graph. A reminder that the "property vs node" choice is a modelling decision, not a fixed rule | https://arxiv.org/abs/2010.16418 |
| Engine schema limits | Some graph products (e.g. Microsoft Fabric Graph, current docs) don't support schema evolution and need a full reload after structural changes. They also advise against loading every column as a property | https://learn.microsoft.com/fabric/graph/design-graph-schema |
| Formal schema / evolution | PG-Schema (property-graph schema language); Bonifati et al. on schema validation and evolution in graph DBs | https://arxiv.org/abs/2211.10962 · https://arxiv.org/abs/1902.06427 |

**Design decision taken from this:** keep the graph as a *rebuildable view* generated from a schema config, so schema growth costs a config edit plus a rebuild, whatever engine we use.

## 4. Healthcare-graph and GNN papers

See `../plan.md` §2.3–2.5: RDPGL (IJCAI 2023, organised medical-insurance gangs), MHAMFD, MHGSL, Yoo et al. 2023 (centrality features beat GNNs), Shekhar et al. (unsupervised, explainable), TAM, HUGE, GADBench, PyGOD.
