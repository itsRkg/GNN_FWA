# Label-Free Graph Learning for Fraud, Waste & Abuse (FWA) Detection in Health Insurance

**Project plan & literature review** · Draft v0.1 · 20 Nov 2026

> Note on terminology: in the payer/insurance industry **FWA = Fraud, Waste and Abuse**. "Analytics" is the activity; "abuse" is the third category of improper payment. This document uses the industry meaning throughout.

---

## 0. TL;DR

- **Goal.** Build a graph neural network (GNN) system that ranks providers, patients, claims and *groups* (collusion rings) by FWA suspiciousness from health insurance claims, **without any labelled fraud data**.
- **What the literature says.**
  1. Healthcare fraud is fundamentally *relational* (provider–patient–doctor–pharmacy rings, referral kickbacks, shared "patients" moved between clinics), so graphs are the right abstraction.
  2. Almost all published healthcare-GNN fraud papers are **supervised**; the label-free healthcare work is mostly **tabular** (peer-comparison + anomaly detection + explanations). The intersection — **unsupervised, heterogeneous, explainable GNNs for health-insurance FWA** — is thin. That is our research gap.
  3. General graph-anomaly-detection (GAD) research gives us the tools: reconstruction (DOMINANT), contrastive (CoLA), one-class homophily (TAM), heterophily-aware unsupervised fraud detection (HUGE, AAAI-25), and zero/few-shot graph foundation models (ARC, UNPrompt, AnomalyGFM, KDD-25).
  4. Two warnings: (a) on labelled benchmarks, **tree ensembles with neighbour-aggregated features often beat specialised GNNs** (GADBench, NeurIPS-23); (b) unsupervised GAD papers frequently **leak labels via hyper-parameter selection**, inflating results. Our evaluation design must guard against both.
- **Proposed approach.** A layered system: domain rules → peer-normalised tabular anomaly baselines → structural graph detectors (dense subgraphs / communities) → **a self-supervised heterogeneous GNN with multi-view anomaly scoring** (reconstruction + local contrast + heterophily-aware affinity + temporal drift) → **weak-supervision / PU-learning loop** that turns investigator feedback and public exclusion lists into labels over time. Every score comes with an explanation (sub-graph + feature attributions + peer comparison).
- **Evaluating without labels.** Synthetic, scheme-specific fraud injection; public proxy labels (US LEIE / CMS revocations); a small public labelled set used *only* for testing; expert review of top-k; label-free model selection.

---

## 1. Problem context

### 1.1 What counts as FWA

| Category | Definition (working) | Typical intent | Examples |
|---|---|---|---|
| **Fraud** | Intentional deception to obtain payment | Intentional | Phantom billing (services never rendered), identity theft / ghost patients, kickbacks for referrals, collusive rings, falsified documents |
| **Waste** | Over-use of services or resources, not necessarily intentional | Usually unintentional | Unnecessary tests/procedures, avoidable admissions, excessive length of stay, duplicate diagnostics |
| **Abuse** | Practices inconsistent with sound medical/business practice that lead to unnecessary cost | Grey zone | Upcoding (billing a costlier code than performed), unbundling (billing components separately), DRG/package manipulation, medically unnecessary services |

Scheme families we should design for (they map to different graph signatures):

| Scheme | Unit of detection | Graph signature |
|---|---|---|
| Upcoding / package inflation | provider, claim | Provider's code-mix shifted towards expensive codes vs. specialty/region peers |
| Unbundling | claim | Co-occurrence of component codes that are normally billed as one bundle |
| Phantom billing / ghost patients | provider, patient | Patients with implausible service sequences; patients that exist only for one provider; claims after death |
| Doctor/hospital shopping | patient | Patient connected to unusually many providers for the same condition / drug |
| Referral kickbacks / self-referral | provider pair, group | Abnormally concentrated referral edges; reciprocal referral loops |
| Collusive rings (patients + hospitals + agents) | group | **Dense bipartite blocks** (many patients × few providers in short time windows), co-visit cliques, shared addresses/phones/bank accounts |
| Duplicate billing | claim | Near-identical claims (same patient, code, date) across or within providers |

### 1.2 Why it matters (scale)

- **Global**: The Global Healthcare Anti-Fraud Network estimates ≈ USD 260 bn/year is lost to health-insurance fraud, roughly 6% of global health spending (cited in Lu et al., 2023).
- **India (AB PM-JAY)**: The National Health Authority runs a **National Anti-Fraud Unit (NAFU)** with State Anti-Fraud Units (SAFUs). Parliamentary replies report that, of 6.66 crore claims processed by NAFU, ~2.7 lakh private-hospital claims were found fraudulent; separately, 3.56 lakh claims worth ₹643 crore were rejected. Near-real-time monitoring and AI-based checks are already in use, and reporting on NHA's system describes >100 continuously refined algorithms. The scheme handles roughly 40,000 claims a day, and NHA, with IIT Kanpur, launched **BODH**, a benchmarking platform that validates AI models on India-specific data.
- **US**: Medicare fraud has been estimated at ~8% of Medicare spending (GAO, cited by O'Malley et al.), and the 2025 DOJ national takedown was the largest in US history.

### 1.3 The core constraint: no labels

Consequences we must design around:

1. **Anomaly ≠ fraud.** A statistically unusual provider may be a tertiary referral centre, a new specialty clinic or a data-entry artefact. The system's output is a **ranked review queue with explanations**, not a verdict.
2. **Extreme imbalance.** With LEIE-derived labels on US Medicare data, the positive rate is ~0.04–0.07%. Any labels we eventually get will be few, noisy and biased towards what investigators already look for.
3. **Positive-unlabelled reality.** Confirmed fraud = positives; "not investigated" ≠ negative. The correct learning frame once some labels exist is **PU learning**, not ordinary classification.
4. **No labelled validation set for tuning.** Hyper-parameter/model selection must itself be unsupervised, or we will fool ourselves.
5. **Adversarial drift and camouflage.** Fraudsters connect to many benign entities to look normal (*relation camouflage*), and schemes evolve.

---

## 2. Literature review

### 2.1 Supervised ML for healthcare fraud (the label-scarcity baseline)

- **The Florida Atlantic University (Khoshgoftaar group) line of work** is the de facto public benchmark: CMS Medicare Part B, Part D and DMEPOS provider-level data, with fraud labels mapped from the **OIG List of Excluded Individuals and Entities (LEIE)** by NPI. Key papers: Bauder & Khoshgoftaar (excluded-provider labels); Herland et al. 2018 (multiple Medicare sources, J. Big Data); Johnson & Khoshgoftaar 2019 (neural networks, class imbalance).
  - *Lesson*: CMS publishes no fraud labels, so LEIE is a **proxy**; class imbalance is extreme (fraud rate ~0.038–0.074%).
  - Kennedy & Khoshgoftaar use an **unsupervised method to generate binary labels** for Part D (datasets up to >5M instances), then train supervised classifiers on them, and report the generated labels are good enough to train effective classifiers. → Directly relevant to our "bootstrap labels" phase.
- **MedFroDetect** (Su et al.) — Part B + LEIE, extreme imbalance.

### 2.2 Unsupervised / explainable healthcare FWA (tabular, non-GNN)

| Work | Data | Method | Why it matters to us |
|---|---|---|---|
| **Shekhar, Leder-Luis & Akoglu** — *Unsupervised ML for Explainable Health Care Fraud Detection* (NBER WP 30946; J. Policy Analysis & Management, 2025) | US Medicare inpatient claims | Fully unsupervised ensemble of three detectors comparing hospitals on claim types expected to be similar; explanations for flagged providers; validated against DOJ anti-fraud lawsuits and case studies | Gold-standard example of **label-free + explainable + externally validated**; reports nearly 5× lift over random targeting of hospitals. Our validation protocol borrows from it. |
| **De Meulemeester et al.** — *Explainable unsupervised AD for healthcare insurance data* (BMC MIDM 2025) | Belgian Christian Health Insurance Fund | Categorical embeddings for high-cardinality codes + SOTA unsupervised AD + SHAP explanations | Shows a practical **investigator-facing workflow**; evaluated with known anomalous providers and expert input. |
| **Suesserman et al.** — *Procedure code overutilization detection* (BMC MIDM 2023) | 100k → 33M claims | Deep autoencoder with feature-weighted loss vs density clustering | Evaluated with **synthetic outliers + manual annotation** — template for label-free evaluation. |
| **Park & Brociner (Falcon Health)** — *From Prediction to Explainable Provider Behavior Profiles for FWA Review* (arXiv 2609.28477, Sep 2026) | Medicare PSPS (1.27M providers, 10 quarters) + 8 client panels | Label-independent profiles: **scale vs service-mix decomposition**, lineage-aware code families, PPMI-factorised procedure embeddings, materiality-weighted review queues | Very recent, very practical. Key insight: separate *growth* from *mix change*; labels (LEIE, CMS revocations) used **only post hoc**. Scale change was the most consistent discriminator. |
| **DRG upcoding** (unsupervised filtering; ER upcoding via severity distributions per diagnosis cluster) | Australian / US | Peer-group distributional tests | Upcoding is best detected **relative to a clinically homogeneous peer group**. |

### 2.3 Graph-based healthcare fraud

| Work | Graph | Supervision | Notes |
|---|---|---|---|
| **Sparrow, *License to Steal*** (classic) | Patient–provider bipartite (188k links) | None (manual) | Found **unnaturally dense cliques** — patients bussed from clinic to clinic. The canonical motivating example for dense-subgraph detection. |
| **Liu et al. (PARC), AAAI** — *Graph Analysis for Detecting FWA in Healthcare Data* | Heterogeneous network of patients, doctors, pharmacies… (millions of nodes) | Mostly unsupervised graph analytics | Early large-scale industrial system; network-based fraud not detectable by per-entity rules. |
| **Paudel, Eberle & Talbert, FLAIRS 2017** | Patient–claim–physician–diagnosis–procedure graphs | Unsupervised (GBAD, structural pattern anomalies) | Graph-based anomaly detection on CMS Medicare data. |
| **O'Malley, Bubolz & Skinner** (NBER WP 28560; Soc Sci Med 2023) | Patient-sharing across home-health agencies (bipartite) | Econometric | **Fraud diffuses through patient-sharing networks**; new bipartite mixture (BMIX) index. Supports using provider–provider shared-patient projections. |
| **FraudAuditor** (arXiv 2303.13491) | Patient **co-visit network** | Unsupervised (Louvain + visual analytics) | Collusive patient groups via spatio-temporal co-visits. Directly reusable as a graph view. |
| **MHAMFD** (Lu et al., BMC MIDM 2023) | Attributed heterogeneous information network (patient, doctor, hospital, department, medicine) | Supervised | Hierarchical attention over multiple behavioural relations; designed with interpretability in mind. |
| **MHGSL** (Hong et al., Heliyon 2024) | Multi-channel heterogeneous graph + graph structure learning | Supervised | Learns graph structure across patient/department/medicine relations. |
| **RDPGL** (Ma et al., IJCAI 2023) | Beneficiary–provider entity graph **+** claim–claim action graph | Supervised | Targets **organised gangs**; community-aware risk diffusion; real medical-insurance dataset. |
| **Yoo, Shin & Kyeong** (IEEE Access 2023) | Provider–beneficiary–physician graph from the Kaggle dataset | Supervised | ⚠️ ML with **graph centrality features beat the best GNN** (+24 pp recall, +14 pp F1). Some later surveys misstate this as "GNNs outperform ML". |
| **HINormer / HybridGNN / RE-GraphSAGE** (Sci. Reports, Nov 2025) | Patient–provider–diagnosis–service heterogeneous graph | Supervised | Recent HGNN comparison for claim-level fraud. |
| **Argade & Gandeeban (Allianz Services India), ISSF 2026** | Provider graph | Supervised | Benchmarks TabPFN, LightGBM, CatBoost vs GraphSAGE on the Kaggle provider-fraud data with cost-sensitive evaluation. Good reference baseline set. |

**Takeaway:** healthcare-graph papers are either (a) supervised GNNs on small/private labelled sets or (b) unsupervised but non-neural graph analytics. **Unsupervised heterogeneous GNNs for healthcare FWA are largely unexplored** → research contribution.

### 2.4 General GNN fraud detection (supervised; ideas we reuse)

- **Camouflage** (CARE-GNN, CIKM 2020): fraudsters use *feature camouflage* and *relation camouflage* (linking to many benign nodes). Fix: similarity-aware neighbour selection per relation.
- **Imbalance** (PC-GNN, WWW 2021): label-balanced sampling + neighbour selection.
- **Heterophily / spectrum** (BWGNN, ICML 2022; GHRN, WWW 2023; SEC-GFD; H2-FDetector): anomalies cause "right-shift" of spectral energy; use band-pass filters or treat homophilic vs heterophilic edges differently. Important because **naïve message passing smooths a fraudster's signal into its benign neighbours**.
- **GADBench** (Tang et al., NeurIPS 2023): 29 models, 10 datasets up to ~6M nodes. **Tree ensembles with simple neighbourhood aggregation (RF-Graph, XGB-Graph) can outperform specialised GAD GNNs.** → We *must* keep a strong "XGBoost/IForest + neighbour-aggregated features" baseline.
- **Explainability**: xFraud (VLDB 2022; heterogeneous GNN + explainer, up to 1.1B nodes at eBay), SEFraud (KDD 2024; self-explainable via mask learning), GNNExplainer + Shapley.

### 2.5 Unsupervised graph anomaly detection (the toolbox)

| Family | Representative methods | Idea | Fit for FWA |
|---|---|---|---|
| Classical structural | FRAUDAR / dense-subgraph mining, community detection (Louvain/Leiden), centrality outliers | Fraud rings form unusually dense blocks | Excellent for **collusion rings**; cheap, explainable |
| Reconstruction | DOMINANT (SDM 2019), AnomalyDAE | Nodes poorly reconstructed (attributes/structure) are anomalous | Baseline; known to struggle with heterophily |
| Contrastive / SSL | CoLA (TNNLS 2021), ANEMONE, GRADATE, SL-GAD | Node vs its ego-subgraph agreement | Good for **contextual anomalies** (provider unlike its neighbourhood) |
| One-class homophily | **TAM** (NeurIPS 2023) | Normal nodes have high local affinity to neighbours; train on truncated graph without non-homophilic edges | Strong reported gains (>10% AUROC/AUPRC on hard sets); intuitive explanation ("unlike its peers") |
| Heterophily-guided unsupervised fraud | **HUGE** (AAAI 2025) | Label-free heterophily metric (HALO) + joint MLP-GNN with asymmetric alignment loss | Built specifically for **unsupervised graph fraud** under camouflage; code available |
| Graph foundation models | ARC (in-context, few-shot), UNPrompt (zero-shot), **AnomalyGFM** (KDD 2025: zero/few-shot via residual features aligned to normal/abnormal prototypes) | Pre-train on graphs with known anomalies, transfer to a new unlabelled graph | Promising for **cold start**; test whether transfer works on claims graphs |
| Dynamic / temporal | GADY (AAAI 2024), streaming sketch methods, CTDG link-anomaly detection; survey: Ekle & Eberle (ACM, 2024) | Bursty / novel edges in time | Schemes appear as **bursts** (new hospital suddenly billing a package for many patients) |

Benchmarks/libraries: **BOND + PyGOD** (NeurIPS 2022; 14 methods, 9 datasets, unified API), **GADBench**, **PyOD** (tabular).

### 2.6 Learning with few / weak / positive-only labels

- **PU learning on graphs**: PU-GNN (graph attention + PU loss for chargeback fraud), GRAB (graph PU without class prior), PU for illicit-node detection; *Uncovering Insurance Fraud Conspiracy with Network Learning* (return-freight insurance) used device-sharing graphs and GNN optimisation with **only positive and unlabelled data**, reporting >80% precision and 44% more suspicious accounts covered.
- **Label scarcity**: graph pre-training with contrastive learning on unlabelled data, then fine-tuning; CGNN (AAAI 2025) for fraud detection with extremely limited labels.
- **Programmatic weak supervision** (Snorkel-style labelling functions): encode investigator rules ("claim after date of death", "> N dialysis sessions/week", "same patient admitted to two hospitals same day") as noisy labellers, combine them with a label model, train the GNN on probabilistic labels.

### 2.7 Model selection without labels (critical methodology)

- Li, Wang & van Leeuwen (DMKD / AAAI 2026 reprint): many SSL-based GAD papers **use labels to choose SSL strategy, hyper-parameters and loss weights — label leakage that severely overestimates performance**. They propose an internal-evaluation strategy instead.
- Ma, Zhao & Akoglu: large study of internal (label-free) model-evaluation strategies for unsupervised outlier detection (39 tasks, 297 models). Deep detectors are highly HP-sensitive (e.g. 37× performance spread for RAE).
- GLAM (Zhao et al., ICDM 2022) and ADAMM: unsupervised model selection for graph-level anomaly detection.

→ Our protocol: **freeze hyper-parameters using only label-free criteria** (score stability across seeds/time windows, agreement-based ensembles, synthetic-injection recall on a separate injection set), then evaluate on proxy labels once.

### 2.8 Data available to us

| Dataset | Content | Labels | Use |
|---|---|---|---|
| **CMS Medicare Part B / Part D / DMEPOS** (public, provider × code aggregates) | Provider-level billing by HCPCS / drug | None; map **LEIE** exclusions by NPI as proxy positives | Large-scale provider graphs (provider–code bipartite); proxy evaluation |
| **OIG LEIE**, CMS revoked-provider list, DOJ case releases | Excluded / revoked providers | Proxy positives | Evaluation only (post-hoc), never training in the core model |
| **Kaggle "Healthcare Provider Fraud Detection Analysis"** | Inpatient, outpatient, beneficiary claims (~138k beneficiaries, ~40k inpatient + ~500k outpatient claims) + provider "potential fraud" flag (~9% of providers) | Provider-level flags (provenance undocumented) | Claim-level heterogeneous graph prototype; **held-out test only** |
| **CMS DE-SynPUF** (2008–10, 5% sample, synthetic) and **CMS Synthetic Medicare Claims PUFs (2023)** | Beneficiary, inpatient, outpatient, carrier, Part D claim files | None | Realistic claim-level graphs for **fraud injection** experiments |
| **Insurance fraud network simulation engine** (Campo et al., arXiv 2308.11659) | Synthetic claims + social network, tunable imbalance | Synthetic | Controlled experiments on network-based fraud |
| **German inpatient fraud simulation** (Schrupp et al., ICCS 2024) | Simulated DRG upcoding etc. on inpatient claims | Synthetic | Template for injecting **upcoding** realistically |
| **Target production data** (TBD: private insurer / TPA / PM-JAY-style scheme) | Claims, pre-auth, hospital empanelment, packages | None (initially) | The real deployment target |

---

## 3. Gaps → our research contributions

1. **Unsupervised heterogeneous GNN for health-insurance FWA.** Existing unsupervised GAD methods (TAM, HUGE, CoLA) are built for *homogeneous* graphs; healthcare claims are inherently heterogeneous (patient, provider, doctor, code, drug, time). Adapting heterophily-aware, label-free objectives to **relation-typed graphs** is new.
2. **Peer-conditional anomaly scoring.** Healthcare "normal" depends on specialty, region, facility tier and case-mix. Anomaly scores should be computed **relative to a clinically comparable peer group**, learned rather than hand-built.
3. **Multi-granularity output.** Claim → provider → patient → ring, with scores that propagate consistently (e.g. ring score from member scores + density).
4. **Honest label-free evaluation.** Scheme-specific synthetic injection + proxy labels + expert review + no label leakage in model selection.
5. **From zero labels to PU learning.** A loop that converts investigator feedback into a PU-trained detector, with measured gain per labelled case.
6. **Explanations investigators accept.** Sub-graph evidence + peer comparison + code-level drivers.

---

## 4. Proposed system

### 4.1 Graph schema (heterogeneous, temporal)

**Node types**

| Node | Key attributes |
|---|---|
| `Patient/Beneficiary` | age band, sex, region, chronic-condition flags, enrolment period, death date |
| `Provider` (hospital/clinic/lab/pharmacy) | type, specialty, tier, empanelment date, beds, region, ownership |
| `Doctor/Practitioner` | specialty, registration, affiliations |
| `Claim` (or Encounter) | amount billed/paid, dates, LOS, admission type, pre-auth, status |
| `Diagnosis code` (ICD) | hierarchy level, embedding |
| `Procedure / package code` (CPT/HCPCS/HBP package) | cost tier, hierarchy, embedding |
| `Drug` | class, cost |
| *(optional)* `Identifier` | phone, address, bank account, device — shared identifiers expose rings |

**Edge types** (all time-stamped): patient–claim, claim–provider, claim–doctor, claim–diagnosis, claim–procedure, claim–drug, doctor–provider (affiliation), provider→provider (referral/transfer), entity–identifier.

**Derived projections (views)**
- *Provider–provider shared-patient graph* (weighted by shared patients within a window) — diffusion & collusion.
- *Patient co-visit graph* (same provider, same day/week) — patient rings (FraudAuditor).
- *Provider–code bipartite* (billing mix) — upcoding/abuse.
- *Claim–claim similarity graph* (same patient/code/date neighbourhoods) — duplicates, action-level patterns (RDPGL).
- *Temporal snapshots* (monthly/quarterly) — drift and bursts.

### 4.2 Features

- **Peer-normalised provider profiles**: volume, patients, claims/patient, amount/claim, LOS, code-mix distribution (as in Falcon: separate **scale** from **mix**), share of high-cost codes, readmission rate, weekend/holiday billing, out-of-region patient share — each as a z-score / percentile **within peer group** (specialty × region × tier).
- **Code embeddings**: ICD/CPT/package embeddings from co-occurrence (PPMI + factorisation or skip-gram over claims), optionally initialised from text descriptions with a clinical language model.
- **Graph features**: degree, weighted degree, PageRank, clustering, k-core number, community membership, bipartite density of ego-network, referral reciprocity/concentration (HHI), shared-identifier counts.
- **Temporal features**: QoQ change in scale & mix, first-use events of codes, burstiness.

### 4.3 Layered detection architecture

```
              ┌────────────────────────────────────────────────────────────┐
 Claims ─────►│ L0  Domain rules / red flags  (also → weak labelling fns)  │
 Provider     ├────────────────────────────────────────────────────────────┤
 master  ────►│ L1  Tabular unsupervised on peer-normalised features       │
 Patient      │     IForest, ECOD, COPOD, AE  (PyOD)  + neighbour-agg feats│
 master  ────►├────────────────────────────────────────────────────────────┤
              │ L2  Structural graph detectors                             │
              │     dense bipartite blocks (FRAUDAR-style), Leiden comms,  │
              │     referral loops, shared-identifier components           │
              ├────────────────────────────────────────────────────────────┤
              │ L3  Self-supervised heterogeneous GNN  (core model)        │
              │     multi-view anomaly scores (see 4.4)                    │
              ├────────────────────────────────────────────────────────────┤
              │ Score fusion (rank-based, label-free weighting)            │
              │ + materiality weighting (₹/$ at risk)                      │
              ├────────────────────────────────────────────────────────────┤
              │ Explanations: subgraph, peer comparison, feature/code SHAP │
              └──────────────┬─────────────────────────────────────────────┘
                             ▼
                  Ranked review queues (claim / provider / patient / ring)
                             │ investigator outcomes
                             ▼
              L4  Weak supervision + PU learning + active learning loop
```

### 4.4 Core model (L3): Peer-aware Heterogeneous Self-supervised Anomaly GNN (working name **PHAN**)

**Encoder.** Relation-aware heterogeneous GNN (HGT or R-GCN/R-GraphSAGE family) over the typed graph, with:
- **Heterophily handling**: separate low-pass and high-pass channels (BWGNN-style band-pass, or GHRN/HUGE-style edge reweighting) so camouflage edges don't wash out signal.
- **Label-free edge truncation**: drop/deweight edges with low attribute affinity during training (TAM idea), estimated per relation type.

**Self-supervised objectives (each yields an anomaly score)**
1. **Contextual reconstruction** – reconstruct a provider's code-mix/amount profile from its neighbourhood (patients, doctors, peer providers). Error = "this provider bills unlike what its patient population implies" → upcoding / unnecessary services.
2. **Local contrast** – node vs ego-subgraph agreement (CoLA / GRADATE style) per relation type; disagreement = contextual anomaly.
3. **Peer affinity (one-class homophily)** – maximise affinity of normal nodes to their *learned* peer group; low affinity = anomaly (TAM / HUGE-HALO generalised to heterogeneous relations).
4. **Temporal predictive deviation** – predict next-period embedding / profile; large deviation or novel edges = drift, burst (e.g. new hospital suddenly mass-billing a package).
5. **Edge plausibility** – link-prediction model over claim–code and patient–provider edges; implausible edges (e.g. procedure inconsistent with diagnosis/age/sex) score claims.

**Granularities**
- Claim score = edge plausibility + claim-node scores.
- Provider score = fusion of (1)–(4) + aggregated claim scores (materiality-weighted).
- Patient score = shopping/co-visit anomalies + claim scores.
- Ring score = density/surprise of a candidate subgraph (from L2) × mean member scores.

**Score fusion.** Rank-normalise each view; combine with label-free weights (e.g. agreement-based / stability-based weighting); avoid tuning weights on labels (Section 5.4).

**Explanations.** For each flagged entity: (a) the top contributing view; (b) peer-comparison table (entity vs peer percentiles); (c) top codes / features by attribution (SHAP or integrated gradients on the decoder); (d) the minimal evidence sub-graph (GNNExplainer / PGExplainer / SEFraud-style masks) — e.g. "18 patients shared with Hospital B, all admitted within 3 days, 90% for package X".

### 4.5 L4: From zero labels to weak/PU supervision

1. **Labelling functions** from rules and domain knowledge → probabilistic labels (Snorkel-style label model).
2. **Proxy positives**: public exclusion/revocation lists (US data) or internal de-empanelment / rejected-for-fraud decisions (target data).
3. **PU fine-tuning** of the GNN head (nnPU / class-prior-free graph PU), keeping SSL losses as regularisers.
4. **Active learning**: send a mix of top-ranked and uncertain/diverse cases to investigators; feed outcomes back. Track *labels needed for X% gain*.
5. Optional: **graph-foundation-model warm start** (AnomalyGFM/ARC) for few-shot adaptation once ~10–50 confirmed cases exist.

---

## 5. Evaluation plan (without ground truth)

### 5.1 Synthetic, scheme-specific injection

Inject on DE-SynPUF / CMS synthetic claims / Kaggle claims (and later production data), at controlled rates and difficulties:

| Scheme | Injection recipe | Expected detector |
|---|---|---|
| Upcoding | For selected providers, shift p% of claims to the next-higher-cost code in the same family | Reconstruction, peer affinity |
| Unbundling | Replace bundle code with its components on p% of claims | Edge plausibility, claim view |
| Phantom billing | Add claims for existing patients with no supporting encounters / after death / implausible sequences | Edge plausibility, temporal |
| Collusive ring | Create k providers × m patients with dense, time-concentrated claims; add camouflage edges to benign nodes | Structural (L2), local contrast, heterophily handling |
| Doctor shopping | Patients visiting many providers for the same drug/condition | Patient view |
| Referral kickback | Concentrated / reciprocal referral edges between a provider pair | Shared-patient graph |
| Duplicate claims | Near-duplicate claims with small perturbations | Claim similarity graph |
| Burst / new scheme | New provider rapidly scaling a single package | Temporal |

Vary: injection rate (0.1–5%), camouflage strength, feature-only vs structure-only vs both. **Use separate injection sets for model selection and for final reporting.**

### 5.2 Proxy labels (external, post hoc)

- US: LEIE exclusions, CMS revocations, DOJ case lists — mapped by NPI, used **only after scores are frozen** (as in Falcon 2026 and Shekhar et al.).
- Target data: historically rejected / de-empanelled cases, audit outcomes.
- Kaggle provider flags: test-only.

### 5.3 Human evaluation

- Blind expert review of top-k (e.g. k = 50) per method with a structured rubric (fraud / waste / abuse / legitimate-explained / data issue).
- Explanation usefulness rating (does the explanation let an investigator form a review question?).

### 5.4 Metrics & protocol

- Ranking: **Precision@k, Recall@k, AUPRC** (primary), AUROC (secondary), lift over random.
- **Money-weighted**: ₹/$ at risk captured in top-k.
- Stability: rank correlation across seeds and adjacent time windows.
- Coverage: % of scheme types caught.
- Fairness: flag rates by facility type/region/size relative to peers.
- **No label leakage**: all HP/loss-weight selection via label-free criteria; report the gap between "oracle-tuned" and "label-free-tuned" to quantify leakage (following Li et al.).

### 5.5 Baselines

1. Rules only.
2. Tabular: IForest, ECOD, autoencoder on peer-normalised features.
3. **XGBoost/IForest + neighbour-aggregated features** (GADBench-style; "RF-Graph/XGB-Graph" analogue in the unsupervised setting).
4. Centrality-features + ML (Yoo et al. style).
5. Structural: dense-subgraph / community scoring.
6. Unsupervised GAD: DOMINANT, CoLA, TAM, HUGE (homogeneous projections via PyGOD/official code).
7. Zero-shot GFM: AnomalyGFM / UNPrompt.
8. Ours (PHAN) + ablations of each view, heterophily handling, peer normalisation.

---

## 6. Roadmap

| Phase | Weeks | Deliverables |
|---|---|---|
| **P0 Scoping** | 1–2 | Confirm target data (insurer/TPA/scheme), access & privacy approvals; FWA scheme catalogue with domain experts; success criteria |
| **P1 Data & graph** | 3–6 | Ingest Kaggle + DE-SynPUF (+ CMS Part B/D + LEIE); canonical heterogeneous schema; projections; feature store; EDA of degree/density distributions |
| **P2 Baselines** | 6–9 | Rules, PyOD tabular, centrality+ML, structural detectors, PyGOD GAD baselines on projections |
| **P3 Injection framework** | 7–10 | Scheme-specific injectors with tunable difficulty & camouflage; evaluation harness; label-free model-selection module |
| **P4 Core model** | 10–18 | PHAN encoder + 5 SSL views; score fusion; ablations; scalability (mini-batch neighbour sampling) |
| **P5 Explanations** | 16–20 | Peer tables, code attributions, evidence subgraphs; investigator-facing report/dashboard |
| **P6 Weak/PU loop** | 18–24 | Labelling functions, PU fine-tuning, active-learning simulation (label budget curves) |
| **P7 Proxy-label & expert eval** | 22–26 | LEIE/CMS post-hoc evaluation; blind expert review; fairness audit |
| **P8 Write-up** | 26–30 | Paper (target: KDD ADS / AAAI AI-for-Social-Impact / CIKM applied / JBI / BMC MIDM) + code release |

---

## 7. Tech stack

- **Graph ML**: PyTorch Geometric (HeteroData, HGT, neighbour loaders) or DGL; PyGOD (unsupervised GAD), GADBench code; official repos for TAM, HUGE, AnomalyGFM.
- **Tabular AD**: PyOD; XGBoost/LightGBM.
- **Graph analytics**: igraph / NetworkX / cuGraph (Leiden, k-core, dense subgraphs); optional Neo4j for investigator exploration.
- **Weak supervision**: Snorkel (or own label model); PU losses (nnPU).
- **Explainability**: Captum, PyG explain module, SHAP.
- **MLOps**: MLflow / W&B, Hydra configs, DVC for data versions.

---

## 8. Risks, ethics & governance

| Risk | Mitigation |
|---|---|
| False positives harm honest providers / delay patient care | Output is a **review queue, never auto-denial**; materiality thresholds; explanations; appeals path |
| Bias against small/rural/specialty providers (they look "unusual") | Peer normalisation; fairness monitoring by provider type/region; human review |
| Proxy labels (LEIE etc.) are biased & delayed | Use only post hoc; report as association, not detection accuracy |
| Label leakage / over-optimistic results | Strict label-free model selection; separate injection sets |
| Adversarial adaptation | Temporal views; periodic retraining; diverse views so one evasion doesn't fool all |
| Privacy | De-identification, minimum necessary data, compliance with applicable law (e.g. India's DPDP Act 2023; HIPAA for US data); keep identifiers hashed |
| Synthetic-to-real gap | Validate injection realism with domain experts; prioritise expert review on real data |

---

## 9. Open questions (to resolve in P0)

1. **Target data**: Which payer/scheme (Indian private insurer, TPA, PM-JAY-like public scheme, or US public data only)? What granularity (claim lines, pre-auth, packages)?
2. **Unit of action**: Is the primary output provider-level audits, claim-level pre-payment holds, or ring investigations?
3. **Any implicit labels?** Rejected claims, de-empanelment, audit outcomes, recoveries — even a few dozen help (PU / few-shot).
4. **Investigator capacity** (k per month) → sets the operating point for Precision@k.
5. **Identifier data** (phones, addresses, bank accounts) available? These are the strongest ring signals.
6. **Code systems** used (ICD-10, CPT/HCPCS, PM-JAY HBP packages) → embeddings & bundling rules.

---

## 10. References

**Healthcare FWA — supervised / labels**
- Bauder & Khoshgoftaar — *The Detection of Medicare Fraud Using Machine Learning Methods with Excluded Provider Labels*. https://cdn.aaai.org/ocs/17617/17617-77660-1-PB.pdf
- Herland, Khoshgoftaar & Bauder (2018) — *Big Data fraud detection using multiple Medicare data sources*, J. Big Data 5. https://doi.org/10.1186/s40537-018-0138-3
- Johnson & Khoshgoftaar (2019) — *Medicare fraud detection using neural networks*, J. Big Data 6:63. https://doi.org/10.1186/s40537-019-0225-0
- Kennedy & Khoshgoftaar — *Impact of Class Imbalance on Unsupervised Label Generation for Medicare Fraud Detection*. https://par.nsf.gov/biblio/10571788
- Medicare fraud ML review noting LEIE fraud rate 0.038–0.074% (medRxiv 2024). https://www.medrxiv.org/content/10.1101/2024.12.30.24319784v1.full.pdf

**Healthcare FWA — unsupervised / explainable**
- Shekhar, Leder-Luis & Akoglu — *Unsupervised ML for Explainable Health Care Fraud Detection*, NBER WP 30946 / JPAM. https://arxiv.org/abs/2211.02927 · https://www.nber.org/papers/w30946
- De Meulemeester et al. (2025) — *Explainable unsupervised anomaly detection for healthcare insurance data*, BMC MIDM 25:14. https://doi.org/10.1186/s12911-024-02823-6
- Suesserman et al. (2023) — *Procedure code overutilization detection from healthcare claims using unsupervised deep learning*, BMC MIDM. https://doi.org/10.1186/s12911-023-02268-3
- Park & Brociner (2026) — *From Prediction to Explainable Provider Behavior Profiles for FWA Review*. https://arxiv.org/abs/2609.28477
- Applications of ML to anomalous ER claims (upcoding). https://arxiv.org/abs/2206.08093

**Graph-based healthcare fraud**
- Liu et al. (PARC) — *Graph Analysis for Detecting Fraud, Waste, and Abuse in Healthcare Data*, AAAI. https://ojs.aaai.org/index.php/AAAI/article/view/19047
- Paudel, Eberle & Talbert (2017) — *Detection of Anomalous Activity in Diabetic Patients Using Graph-Based Approach*, FLAIRS. https://cdn.aaai.org/ocs/15455/15455-68704-1-PB.pdf
- O'Malley, Bubolz & Skinner — *The Diffusion of Health Care Fraud: A Network Analysis*, NBER WP 28560. https://www.nber.org/papers/w28560
- *FraudAuditor: A Visual Analytics Approach for Collusive Fraud in Health Insurance*. https://arxiv.org/abs/2303.13491
- Lu et al. (2023) — *MHAMFD: health insurance fraud detection with attributed HIN + hierarchical attention*, BMC MIDM. https://doi.org/10.1186/s12911-023-02152-0
- Hong et al. (2024) — *MHGSL: multi-channel heterogeneous graph structure learning*, Heliyon. https://doi.org/10.1016/j.heliyon.2024.e30045
- Ma et al. (2023) — *RDPGL: Fighting against Organized Fraudsters Using Risk Diffusion-based Parallel GNN*, IJCAI. https://www.ijcai.org/proceedings/2023/0681.pdf
- Yoo, Shin & Kyeong (2023) — *Medicare Fraud Detection Using Graph Analysis: ML vs GNN*, IEEE Access 11. https://doi.org/10.1109/ACCESS.2023.3305962
- HINormer / HybridGNN / RE-GraphSAGE for medical-insurance claims, Scientific Reports 15 (Nov 2025). https://zuscholars.zu.ac.ae/works/7776
- Argade & Gandeeban (2026) — *Benchmarking TabPFN Against Traditional and Relational Models for Provider Fraud Detection*, ISSF. https://www.atlantis-press.com/proceedings/issf-26/126025139

**GNN fraud / anomaly detection (general)**
- Dou et al. (2020) — *CARE-GNN: Enhancing GNN-based Fraud Detectors against Camouflaged Fraudsters*, CIKM. https://arxiv.org/abs/2008.08692
- Xu et al. — *Revisiting Graph-Based Fraud Detection in Sight of Heterophily and Spectrum (SEC-GFD)*. https://arxiv.org/abs/2312.06441
- Tang et al. (2023) — *GADBench*, NeurIPS D&B. https://arxiv.org/abs/2306.12251
- Liu et al. (2022) — *BOND / PyGOD*, NeurIPS D&B. https://arxiv.org/abs/2206.10071
- Qiao & Pang (2023) — *TAM: Truncated Affinity Maximization*, NeurIPS. https://arxiv.org/abs/2306.00006
- Pan et al. (2025) — *HUGE: Label-Free Heterophily-Guided Unsupervised Graph Fraud Detection*, AAAI. https://arxiv.org/abs/2502.13308
- Qiao et al. (2025) — *AnomalyGFM: Graph Foundation Model for Zero/Few-shot Anomaly Detection*, KDD. https://arxiv.org/abs/2502.09254
- Ekle & Eberle (2024) — *Anomaly Detection in Dynamic Graphs: A Comprehensive Survey*, ACM (doi:10.1145/3669906). https://arxiv.org/abs/2406.00134
- GADY — *Unsupervised Anomaly Detection on Dynamic Graphs*, AAAI 2024. https://arxiv.org/abs/2310.16376
- Rao et al. (2022) — *xFraud: Explainable Fraud Transaction Detection*, PVLDB. https://arxiv.org/abs/2011.12193
- Li et al. (2024) — *SEFraud: Graph-based Self-Explainable Fraud Detection*, KDD. https://arxiv.org/abs/2406.11389
- Classic methods to cite from their original venues: DOMINANT (Ding et al., SDM 2019), CoLA (Liu et al., IEEE TNNLS 2021), GRADATE (Duan et al., AAAI 2023), PC-GNN (Liu et al., WWW 2021), BWGNN (Tang et al., ICML 2022), GHRN (Gao et al., WWW 2023), HGT (Hu et al., WWW 2020), FRAUDAR (Hooi et al., KDD 2016), nnPU (Kiryo et al., NeurIPS 2017), Snorkel (Ratner et al., VLDB 2017).

**Label scarcity, PU & model selection**
- Choi et al. — *PU GNN: Chargeback Fraud Detection via GAT with Imbalanced PU Labels*. https://arxiv.org/abs/2211.08604
- *Uncovering Insurance Fraud Conspiracy with Network Learning* (PU optimisation for GNNs). https://arxiv.org/abs/2002.12789
- GRAB — *Graph-based PU learning without class prior*, KAIS. https://doi.org/10.1007/s10115-022-01702-8
- Li, Wang & van Leeuwen — *Towards Automated SSL for Truly Unsupervised Graph Anomaly Detection*. https://arxiv.org/abs/2501.14694
- Ma, Zhao & Akoglu — *A Large-scale Study on Unsupervised Outlier Model Selection*. https://arxiv.org/abs/2104.01422
- Zhao et al. (2022) — *GLAM: Graph Anomaly Detection with Unsupervised GNNs*, ICDM. https://arxiv.org/abs/2210.09535

**Data & simulation**
- Kaggle — Healthcare Provider Fraud Detection Analysis. https://www.kaggle.com/datasets/rohitrox/healthcare-provider-fraud-detection-analysis
- CMS DE-SynPUF. https://www.cms.gov/mmrr/News/mmrr-news-2013-01-synpuf.html
- CMS Synthetic Medicare Claims PUFs — User Guide (2023). https://data.cms.gov/sites/default/files/2023-05/d51e1218-68c3-4c7c-9598-0b81f22fe903/User%20Guide%20-%20CMS%20Synthetic%20RIF%20Files%20May%202023_AM508_v2.pdf
- Campo et al. — *An engine to simulate insurance fraud network data*. https://arxiv.org/abs/2308.11659
- Schrupp et al. (2024) — *Simulation and Detection of Healthcare Fraud in German Inpatient Claims Data*, ICCS. https://www.iccs-meeting.org/archive/iccs2024/papers/148350234.pdf
- SOA (2026) — *AI-Based Synthetic Medical Claims Data Generation: A Practical Guide for Actuaries*. https://beta.soa.org/globalassets/assets/files/resources/research-report/2026/2026-05-synthetic-claims.pdf

**India context**
- PIB — Anti-fraud system for AB-PMJAY (NAFU/SAFU). https://pib.gov.in/PressReleasePage.aspx?PRID=1847423
- Rajya Sabha reply, Feb 2025 (6.66 crore claims processed; ~2.7 lakh private-hospital claims fraudulent). https://rsdebate.nic.in/bitstream/123456789/758902/1/PQ_267_11022025_U926_p424_p426.pdf
- Rajya Sabha reply, Mar 2025 (3.56 lakh claims worth ₹643 crore rejected). https://rsdebate.nic.in/bitstream/123456789/759031/1/PQ_267_11032025_U1403_p425_p426.pdf
- NHA penalties and >100 detection algorithms (Medical Dialogues, citing NHA Annual Report 2025-26). https://medicaldialogues.in/news/health/hospital-diagnostics/ayushman-bharat-fraud-national-health-authority-slaps-rs-114-crore-penalty-on-2842-hospitals-175384
- BODH benchmarking platform & ~40k claims/day (Omnicuris). https://www.omnicuris.com/medshots/daily_updates/healthcare-fraud-detection-ai-ayushman-bharat
