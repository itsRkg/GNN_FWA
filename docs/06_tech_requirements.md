# 06 · Technical requirements: supervised claim FWA model on cluster_1

**Version 2.0**, 1 Dec 2026 (Session 8, consolidated). This version keeps only what is in force for **our cluster, `abhi-prod-analytics-cluster_1`**. The full history (stock 17.3 LTS ML set, routes A/B, the Runtime 18 LTS plan for a new cluster) is in `archive/docs/06_tech_requirements_v1.3.md` and `archive/requirements/`.

**Labels:** ✅ **Tested** = run by us on a replica of cluster_1's installed versions (Python 3.12.3, local Spark 4.0.0). 📄 **Source** = official page (see Sources). ❓ **[CONFIRM]** = not checked from here. Nothing has been run on Databricks itself yet.

Files that go with this doc:

| File | What it is |
|---|---|
| `requirements/requirements-gnnfwa-cluster1-C.txt` | **The install list for cluster_1** (route C). Header has the steps, wheel names and SHA-256 |
| `requirements/cluster1-observed-constraints.txt` | Versions already on cluster_1; used with `pip -c` so nothing that works gets changed |
| `requirements/requirements-gnnfwa-cluster1-C-lock.txt` | Every package the install adds (39, incl. dependencies) |
| `requirements/package_licences_cluster1.csv` | Licence of every package in the tested cluster_1 environment, marked "already on cluster" or "added by route C" |
| `notebooks/00a_cluster_diagnose.py` | Run first: runtime, where each package comes from, torch copies, GPU leftovers, GraphFrames import |
| `notebooks/00_env_check.py` | 11 PASS/FAIL checks covering every technical step the models need (§8) |
| `docs/07_model_build_blueprint.md` | How each model is built (features, training, batching) |

---

## 1. Goal

- **Main:** supervised **claim-level** fraud classification with **reasons for each flagged claim**. It must beat the current claims model (~65%, probably recall on fraud labels, bible A24) on the **same test claims, at the same alert volume**.
- **Secondary:** hospital and agent fraud identification. **Welcome:** clustering and soft signals.

## 2. Open questions

| # | Question | Owner | Why it matters |
|---|---|---|---|
| T1 | What exactly is "65%"? Recall at what number of flagged claims, on which period? | Current model owner | Fair comparison (`docs/07` §3.1) |
| T2 | Where does the fraud label come from (SIU outcome, fraud repudiation, recovery)? Is there a **label/decision date**? | Data owner | Defines the target; the date is needed for time-correct features |
| T3 | Are only investigated claims labelled? What share? | Data owner | Selection bias |
| T4 | Fraud rate (labelled set, overall) | Data owner | Class weights, realistic precision |
| T5 | When is a claim scored (pre-auth / intimation / later)? | Business | Which fields are allowed as inputs |
| T6 | Current model's features and algorithm | Current model owner | Rebuild it as M0 |
| T7 | Volumes: claims/year, years of history, hospitals, agents | Data owner | Driver size (§11) |
| T8 | Investigator capacity (claims reviewed / month) | Business | Operating point |
| T9 | Hospital / agent labels (de-empanelment, terminations)? | Data owner | Supervised entity models or roll-ups |
| T10 | cluster_1: **ML or standard** runtime? **Access mode**? (Known: 17.3, Spark 4.0.0, Scala 2.13, Python 3.12.3) | Platform team / `00a` | §5 step 4; GraphFrames needs dedicated mode |
| T11 | Can the cluster reach **Maven Central**? (Known from the user: it can't reach download.pytorch.org or data.pyg.org → wheels go through the volume. PyPI is assumed reachable ❓) | Platform / InfoSec | §5: Maven or JAR upload |
| T12 | Compliance call on `nvidia-nccl-cu12` (NVIDIA proprietary licence), already on the cluster as a dependency of xgboost 3.0.0 | Compliance | §6.3 |

---

## 3. Compliance constraints

| # | Constraint | Source | Design consequence |
|---|---|---|---|
| C1 | Policy and claim records stay in data centres in India | IRDAI records regulations (2015, consolidated 2025); IRDAI Information & Cyber Security Guidelines 2023 📄 | All data, features, graphs, models and scores stay **inside our Databricks workspace** (Delta tables in Unity Catalog). No external graph server, SaaS or laptop copy |
| C2 | No new servers or services without approval | Company IT | Only our Databricks cluster and jobs. No Neo4j / TigerGraph / PuppyGraph |
| C3 | Only approved software | InfoSec ❓[CONFIRM the actual rule] | Every package listed with version, source and licence (§6, CSV). No GPL/LGPL/AGPL added |
| C4 | Personal data minimisation (DPDP Act 2023, Rules 2025, phased to May 2027) | Legal / DPO ❓[CONFIRM] | Pseudonymised ids in model tables; no names/contacts as features; Unity Catalog grants |
| C5 | Fraud monitoring governance | IRDAI Insurance Fraud Monitoring Framework Guidelines 2025 (in force 1 Apr 2026) 📄 | Output = **ranked review queue with reasons**, never auto-rejection; audit trail per score (model version, feature-set version, inputs, reasons) |
| C6 | CPU only | Cluster | CPU builds only (`+cpu` torch); no CUDA packages added |
| C7 | No model weights or data downloaded from outside at run time | InfoSec ❓[CONFIRM] | Nothing in the set downloads models. Pretrained weights need approval first (§7, F9) |

> **On "Neo4j is not allowed because it's open source":** PyTorch, Spark and most of this stack are open source too. The objection is more likely that Neo4j is a **separate database server** holding a copy of claim data, or its licence (Community = GPLv3, Enterprise = commercial). Please confirm which, because it decides what else is blocked.

---

## 4. Graph store decision: no graph database

A graph database helps investigators click through a graph; it is **not needed** to build features or train a GNN. The graph is **node tables + edge tables** in Delta (a rebuildable view, bible D7), loaded in the notebook as:
- PyG `HeteroData` for the GNN;
- GraphFrames on Spark for large-scale graph algorithms;
- NetworkX on the driver for smaller projections.

| Option | Verdict | Reason |
|---|---|---|
| Delta node/edge tables in Unity Catalog | ✅ Use | Already approved, versioned, governed, stays in the workspace |
| GraphFrames 0.12.3 | ✅ Use | Apache-2.0; JARs on our cluster; ✅ tested on Spark 4.0.0 |
| NetworkX (3.7 on cluster) | ✅ Use | BSD-3; driver-side projections, Louvain, PageRank |
| PyTorch Geometric 2.8.1 | ✅ Use | MIT; heterogeneous GNNs, temporal sampling, explanations |
| DGL | ❌ | NVIDIA's DGL container notes recommend moving to PyG 📄 |
| Neo4j (any edition) | ❌ | Separate server + copy of data; GPLv3 or commercial |
| Neo4j Virtual Graph / PuppyGraph | ⏸ Later | Commercial engines on top of Delta; still an extra service |
| Kuzu | ❌ | Project archived Oct 2025 📄 |
| BigQuery Graph | ❌ | Other cloud; data would leave our platform |

---

## 5. cluster_1 and how to install

### 5.1 The cluster

| Item | Value |
|---|---|
| Cluster | `abhi-prod-analytics-cluster_1` (Azure Databricks) |
| Runtime | 17.3 · Spark 4.0.0 · Scala 2.13 · Python 3.12.3 (screenshot + 📄) |
| Driver / workers | Standard_E8as_v4 (64 GB, 8 cores) + 2 × Standard_E8as_v4 |
| State on 1 Dec 2026 | A CUDA **torch 2.15.0** cluster library that fails on import (`libtorch_cuda.so: undefined symbol: ncclCommResume`). No PyG, pyg_lib, captum, pyvis, reportlab, simple-icd-10. **No GraphFrames** (confirmed by the user) |

### 5.2 Decision: route C

Keep every library already installed (versions in `cluster1-observed-constraints.txt`, all ✅ tested together), remove the broken torch, and **add**:

| Package | Version | Source | Why this version |
|---|---|---|---|
| torch | **2.14.0+cpu** | wheel in the volume | Newest torch with a PyG `pyg_lib` build (newest PyG CPU page = torch 2.14.0 📄). torch 2.15.0+cpu exists but has **no pyg_lib**; without it `NeighborLoader` fails ✅ tested |
| pyg_lib | **0.9.0+pt214cpu** | wheel in the volume (not on PyPI) | Built for torch 2.14 CPU; required for neighbour sampling ✅ |
| torch_geometric | 2.8.1 | PyPI | GNN (M3/M4) |
| captum | 0.9.0 | PyPI | GNN explanations |
| pyvis | 0.3.2 | PyPI | graph pictures in HTML |
| reportlab | **4.5.1** | PyPI | PDF; 5.x would need pillow ≥ 13 (cluster has 11.1.0) |
| simple-icd-10 | 2.1.1 | PyPI | ICD tree |
| graphframes-py | **0.12.3** | PyPI | GraphFrames Python API; no required dependencies |
| GraphFrames JAR | **`io.graphframes:graphframes-spark4_2.13:0.12.3`** | Maven Central (cluster library) | Spark 4 / Scala 2.13 build; newest release (checked 1 Dec 2026). Must be the **same version** as graphframes-py |

**Not in the request, on purpose:**
- **xgboost-cpu 3.1.1**: it installs next to the cluster's xgboost 3.0.0 and both write the same `xgboost` folder. `import xgboost` silently became 3.1.1 while pip still listed 3.0.0; uninstalling either later deleted xgboost ✅ tested. Keep xgboost 3.0.0. If compliance rejects `nvidia-nccl-cu12` (T12): uninstall xgboost 3.0.0 + nvidia-nccl-cu12 first, then install `xgboost-cpu==3.0.0` (✅ tested drop-in).
- **mlflow (full)**: mlflow-skinny 3.0.1 on the cluster is enough (check 10 ✅).

### 5.3 Steps

1. **Remove** the cluster-library torch 2.15.0 and GPU leftovers (`nvidia-*` **except `nvidia-nccl-cu12`**, which xgboost needs; `triton`): cluster → Libraries → uninstall → **restart the cluster**.
2. **Volume** `/Volumes/abhi_bi_platform_prod/ga/vol_analytics/Risheek/wheels/libs/` gets:

   | File | SHA-256 |
   |---|---|
   | `torch-2.14.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl` (196 MB) | `a09987c95ec4cffdb6df798d3d641558110a334cfccce22f2f046d83142bc260` |
   | `pyg_lib-0.9.0+pt214cpu-cp310-abi3-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` (2.4 MB) | `ee2d43117bda52bf65d6ff0695a44c10552f376ee7cac43e0157b88ed458f10f` |

   (`graphframes_py-0.12.3-py3-none-any.whl`, 97 KB, from PyPI: `ecf4ab9aa75757c8214d3e80127466042f562227d99bdf30bc5bb708f4160f48`.)
3. **GraphFrames JAR** (cluster library): Libraries → Install new → Maven → `io.graphframes:graphframes-spark4_2.13:0.12.3`; Exclusions: `org.scala-lang:scala-library` (precaution: the runtime already has Scala 2.13; Spark's own resolver left it out in testing). It brings three more JARs. If Maven Central is blocked (T11), upload all four to the volume and install each as a JAR library:

   | JAR | SHA-256 |
   |---|---|
   | `graphframes-spark4_2.13-0.12.3.jar` | `a78958f7ea3ac89ed1ea9dbbd1546f403d94151e969bb0de96e33697a5f49f50` |
   | `graphframes-graphx-spark4_2.13-0.12.3.jar` | `385ea9934bdeedff9cd4591df66ada45ce739148f15fe947a032886997626675` |
   | `datasketches-java-6.2.0.jar` | `1b55103e1f7564150a0867eca4ce3bca13cd5935a32c199a5e738f8c5c24901a` |
   | `datasketches-memory-3.0.2.jar` | `a3dbdec4de16bf2b0a4c9b1b253bd4064d587675fc76063f8972cdfa104c66cb` |

   (Files as resolved from Maven Central in testing; three of them were also matched against Maven's published SHA-1.)
4. Run **`notebooks/00a_cluster_diagnose.py`** (imports nothing heavy). It answers T10: if a **runtime** torch 2.7.0 shows up after step 1, cluster_1 is the ML runtime. Route C then replaces that torch inside the notebook; this was **not** tested with the ML runtime's `torchvision 0.22.0` present. If pip reports a conflict, use the archived **route A** (keeps torch 2.7.0, pyg_lib 0.5.0+pt27cpu, ✅ tested: `archive/requirements/requirements-gnnfwa-cluster1-A.txt`).
5. **Install** (first cell, dedicated access mode):
   ```
   %pip install -r requirements-gnnfwa-cluster1-C.txt -c cluster1-observed-constraints.txt
   dbutils.library.restartPython()
   ```
   `-c` holds every installed version fixed. Expected: only additions (39 packages, `-C-lock.txt`), nothing changed.
6. Set the GraphFrames checkpoint folder (a volume path) and the MLflow experiment at the top of `00_env_check.py`, run it (profile `cluster1-C` is picked automatically from torch 2.14), then run `notebooks/run_all.py`.

**Expected harmless output:** importing PyG under torch 2.14 prints a `FutureWarning` about `torch.jit.script`; GraphFrames 0.12.3 logs that its default connected-components algorithm is deprecated and uses `two_phase` instead.

**Rule:** never add unpinned libraries ("latest") to the cluster's Libraries tab: that is how the CUDA torch 2.15 arrived. Every addition goes through §9.

**Fallback if torch 2.14 is refused:** route B (torch 2.9.0+cpu + pyg_lib 0.7.0+pt29cpu, ✅ tested), `archive/requirements/requirements-gnnfwa-cluster1-B.txt`.

---

## 6. Component register (cluster_1 after route C)

### 6.1 What each library is for

Used-by codes: **D** data/snapshot tables · **I** insights (360s, peer tables, HTML, PDF) · **G** graph soft signals · **M0–M4** models · **X** explanations · **F#** future experiments (§7). "Check" = `00_env_check` check number (§8).

| Component | Version on cluster_1 | Licence | Status | Used by | Check |
|---|---|---|---|---|---|
| Python / Spark | 3.12.3 / 4.0.0 | PSF / Apache-2.0 | runtime | all; D, G, S | 1, 11 |
| numpy, pandas, pyarrow, scipy | 2.1.3, 2.2.3, 19.0.1, 1.15.1 | BSD-3 / Apache-2.0 | on cluster, keep | all | 1 |
| scikit-learn | 1.6.1 | BSD-3 | on cluster, keep | G (IsolationForest, KMeans, HDBSCAN), calibration, metrics | 6 |
| PyYAML | 6.0.2 | MIT | on cluster, keep | D (schema YAML) | 1 |
| mlflow-skinny | 3.0.1 | Apache-2.0 | on cluster, keep | tracking, registry | 10 |
| lightgbm | 4.6.0 | MIT | on cluster, keep | M0, M1, M2, M4 | 6 |
| xgboost | 3.0.0 | Apache-2.0 (+ `nvidia-nccl-cu12` dependency, T12) | on cluster, keep | M0 if the current model is XGBoost | 6 |
| shap | 0.54.1 | MIT | on cluster, keep | X (reasons for M1/M2/M4) | 6 |
| imbalanced-learn | 0.13.0 | MIT | on cluster, keep | F2 | 8 |
| optuna | 4.7.0 | MIT | on cluster, keep | F1 | 7 |
| networkx | 3.7 | BSD-3 | on cluster, keep | I, G (Louvain, PageRank, ego-graphs) | 9 |
| plotly, matplotlib, pillow | 5.24.1, 3.10.0, 11.1.0 | MIT / PSF-based / MIT-CMU | on cluster, keep | I | run_all |
| faker | 40.63.0 | MIT | on cluster, keep | synthetic data (dev only) | run_all |
| torch | 2.14.0+cpu | BSD-3 and other permissive (wheel metadata) | **add** | M3, M4 | 4 |
| torch_geometric | 2.8.1 | MIT | **add** | M3, M4, X | 2–5 |
| pyg_lib | 0.9.0+pt214cpu | MIT (+ BSD file from FBGEMM) | **add** | M3 neighbour sampling (required) | 3–4 |
| captum | 0.9.0 | BSD-3 | **add** | X (GNN attributions) | 5 |
| graphframes-py + JARs | 0.12.3 | Apache-2.0 | **add** | G (components, label propagation, PageRank, motifs) | 11 |
| pyvis | 0.3.2 | BSD | **add** | I (graph pictures) | run_all |
| reportlab | 4.5.1 | BSD | **add** | I (PDF) | run_all |
| simple-icd-10 | 2.1.1 | CC0 | **add** | D, I (ICD tree) | run_all |

### 6.2 What each stage reads, uses and writes

| Stage | Reads (Delta tables) | Libraries | Writes | Runs on |
|---|---|---|---|---|
| R0 Label join + time split | raw claim/policy/sourcing tables, label source (T2) | PySpark, pandas, PyYAML | `claim_labels` (claim_id, label, label_known_date, split) | Spark |
| R1 Snapshots / features | raw tables, `claim_labels` | PySpark (+ `src/clean`, `src/insights` logic ported to Spark) | `snap_hospital_m`, `snap_agent_m`, `snap_peer_m`, `claim_features_asof` | Spark |
| Insights (360s, peer tables, HTML/PDF) | snapshot tables, `claim_scores` | pandas, NetworkX, plotly, pyvis, matplotlib, reportlab | HTML / PDF / dashboard tables | driver |
| G Graph soft signals | `nodes_*`, `edges_*` (dated) | GraphFrames, NetworkX, scikit-learn | `snap_community_m`, cluster ids, anomaly scores | Spark + driver |
| M0 Rebuild current model | its feature set (T6) | LightGBM or XGBoost, scikit-learn | MLflow run | driver |
| M1 / M2 GBDT | `claim_features_asof` (feature_set v1 / v2) | LightGBM, scikit-learn, optuna, imbalanced-learn, SHAP | MLflow model + SHAP reasons | driver |
| M3 Hetero GNN | `nodes_*`, `edges_*`, `claim_features_asof` | torch, PyG, pyg_lib, captum | MLflow model + embeddings table | driver (CPU) |
| M4 Hybrid | M2 scores/features + M3 out-of-time embeddings | LightGBM, scikit-learn, SHAP | MLflow model | driver |
| S Scoring job | latest snapshots + registered models | as above | `claim_scores`, `hospital_scores`, `agent_scores` | Databricks Job |

### 6.3 Licences (`requirements/package_licences_cluster1.csv`, 117 packages in the tested environment)

- **Added by route C (39): all permissive** (MIT, BSD, Apache-2.0, ISC, PSF, CC0). No GPL/LGPL/AGPL.
- **Already on the cluster, not added by us:** MPL-2.0 `certifi`, `tqdm` (weak, file-level copyleft); `nvidia-nccl-cu12` **NVIDIA proprietary**, a dependency of xgboost 3.0.0 (T12).
- Two replica-only rows (`pyspark`, `py4j`) stand in for the Spark the runtime provides; `pip` is the replica's own tool.

---

## 7. Future experiments: covered or not

The rule: a new experiment **reads the same Delta tables** (§6.2) and writes **new** columns, tables or MLflow runs; it never edits existing ones. A new feature set gets a new `feature_set_version`; a new model gets a new MLflow run.

| # | Experiment | What it needs | Covered? | If not / risk |
|---|---|---|---|---|
| F1 | Hyper-parameter search (GBDT, GNN) | optuna | ✅ (check 7) | — |
| F2 | Class imbalance: under/over-sampling, focal loss, class weights | imbalanced-learn, torch | ✅ (checks 8, 4) | No SMOTE on graph data (`docs/07`) |
| F3 | Other GNN layers: GAT, GATv2, HGT, RGCN, graph transformers | torch_geometric | ✅ same package (HGT forward ✅ check 4) | — |
| F4 | Temporal / dynamic GNN (TGN-style memory) | torch_geometric | ✅ same package (not separately tested) | Run a small test before planning on it |
| F5 | Unsupervised graph anomaly scores (DOMINANT-, CoLA-style) | torch_geometric | ✅ implement with PyG | **PyGOD not recommended**: last release 1.1.0 (Feb 2024), classifiers list Python ≤ 3.11 📄 |
| F6 | More tabular anomaly detectors (ECOD, COPOD) | PyOD | ❌ not in set | PyOD 3.6.9 (BSD-2, Python ≥ 3.9) 📄. Add via §9 |
| F7 | PU learning, weak supervision with rule-based labels | torch, scikit-learn | ✅ own code | Avoid adding a framework unless needed |
| F8 | Per-column tabular encoders (Relational Deep Learning) | pytorch-frame | ❌ not in set | pytorch-frame 0.3.0 (MIT, Python ≥ 3.10) 📄; torch compatibility not stated, so test first (§9) |
| F9 | ICD / procedure text embeddings | sentence-transformers + **pretrained weights download** | ❌ not in set | Needs weights from outside (C7). In-house alternative: co-occurrence embeddings (PPMI + SVD with scipy/scikit-learn) ✅ |
| F10 | Leiden communities | igraph / leidenalg | ❌ **GPL**, avoid | Louvain (NetworkX) or label propagation (GraphFrames) ✅ |
| F11 | CatBoost | catboost | ❌ not in set | Apache-2.0; add via §9 if needed |
| F12 | Graph bigger than driver RAM | — | partial | Spark does features; GNN mini-batch sampling is memory-bounded. Beyond that: bigger driver, or GPU (new CUDA wheels, new approval) |
| F13 | LLM-written narrative from reason templates | model served inside the workspace | ❌ not in v1 | Only with InfoSec approval; never an outside API |
| F14 | Investigator UI | Databricks dashboards / Apps, or our static HTML | ✅ HTML builder tested; Apps ❓[CONFIRM enabled] | — |

---

## 8. Verification

### 8.1 `notebooks/00_env_check.py`: run on the cluster first (block R0)

| # | Check | Proves | Protects |
|---|---|---|---|
| 1 | Versions | Every expected version present (profile `cluster1-C`) | everything |
| 2 | HeteroData build | Heterogeneous graph with time, reverse edges, validation | M3 |
| 3 | Temporal NeighborLoader | Every sampled claim is no newer than its seed claim (**no future leak**) | M3, time-correctness |
| 4 | Hetero GNN train + HGT | GraphSAGE via `to_hetero` trains on CPU with `pos_weight`; HGT runs | M3, F3 |
| 5 | Captum on hetero GNN | Integrated-gradients attributions per node type | X |
| 6 | LightGBM / XGBoost / SHAP / calibration / soft signals | GBDT training, SHAP reasons, isotonic calibration, IsolationForest, HDBSCAN, KMeans | M0–M2, M4, X, G |
| 7 | optuna | Hyper-parameter search | F1 |
| 8 | imbalanced-learn | Resampling | F2 |
| 9 | NetworkX | Louvain + PageRank on a projection | I, G |
| 10 | MLflow | Tracking + PyTorch model logging | all models |
| 11 | GraphFrames | Connected components, label propagation, PageRank on Spark | G |

Also run `notebooks/run_all.py` once: it covers the insight/report stack (B1–B4 + PDF).

### 8.2 What was tested (1 Dec 2026, replica of cluster_1)

| Test | Result |
|---|---|
| Route C install with `-c cluster1-observed-constraints.txt` | ✅ only additions; nothing already installed changed; `pip check` clean |
| `00_env_check`, profile `cluster1-C`, incl. GraphFrames 0.12.3 on Spark 4.0.0 | ✅ **11/11 PASS** (re-run 21:20 with the final profile) |
| `run_all.py` from a clean folder | ✅ B1 29/29, B2 16/16, B3 6/6, HTML + PDF |
| Install from a local wheel folder standing in for the volume | ✅ |
| torch 2.15.0+cpu + PyG without pyg_lib | ❌ `NeighborLoader`: "requires either 'pyg-lib' or 'torch-sparse'" |
| xgboost-cpu 3.1.1 next to xgboost 3.0.0 | ❌ silent module overwrite (§5.2) |
| Full-batch GNN without pyg_lib (no sampling) | ✅ trains → fallback (§10, B1) |

**Still to prove on the cluster:** runtime type and access mode (T10), Maven install (T11), Unity Catalog volumes, workspace MLflow, real data volumes.

---

## 9. Change control (new experiments, upgrades)

1. **The lock file is the truth.** Every MLflow run logs `pip freeze`, the runtime version, `feature_set_version` and the git commit. When logging a PyTorch model, pass `pip_requirements`: MLflow otherwise drops the `+cpu` tag (✅ seen: it logs `torch==2.14.0`), and a reinstall would fetch the CUDA build.
2. **Adding a library** (e.g. F6, F8, F11): (a) licence: no GPL/AGPL/proprietary without InfoSec approval; (b) on PyPI or the approved mirror? if not, plan the volume route; (c) a wheel exists for Python 3.12 + manylinux x86_64; (d) it resolves with `-c cluster1-observed-constraints.txt` and with torch 2.14.0; (e) add it to the requirements file, regenerate the lock and licence CSV; (f) add a check to `00_env_check`; (g) rerun both notebooks; (h) note it in the handover.
3. **torch, torch_geometric and pyg_lib move together.** The pyg_lib wheel is built per torch version (`pt214cpu`).
4. **Upgrade only for a runtime change or a security fix**, on a separate cluster; rerun `00_env_check`, `run_all.py` and a model regression (same test month: metrics and score correlation vs the previous model).
5. **Keep a versioned copy of the wheels/JARs per release** in the volume (e.g. `.../wheels/2026-12-01/`), so a mirror outage or a removed package can't stop a retrain.

---

## 10. Known blockers and fallbacks

| # | Risk | Evidence | Fallback |
|---|---|---|---|
| B1 | `pyg_lib` not obtainable | ✅ sampling fails without it | (1) Wheel in the volume (planned). (2) **Full-batch** GNN without sampling (✅ tested); time-correctness then comes from monthly as-of snapshot graphs. (3) Ship M2/M4 without the GNN |
| B2 | torch from plain PyPI | Linux wheel is the CUDA build (how 2.15 CUDA arrived) | `+cpu` wheel from the volume only |
| B3 | NVIDIA proprietary package via xgboost | ✅ in metadata | Compliance call (T12); `xgboost-cpu==3.0.0` swap (✅ tested) or LightGBM only |
| B4 | A library would upgrade an installed package | ✅ reportlab 5.x needs pillow ≥ 13 | `-c` constraints; reportlab 4.5.1 |
| B5 | Standard access mode | 📄 Maven/JAR allowlist; no `SparkContext` | Dedicated mode. Otherwise get the allowlist entry; for components/LPA fall back to NetworkX on the driver |
| B6 | Maven Central blocked | — | Upload the 4 JARs (§5.3 step 3) |
| B7 | cluster_1 turns out to be the ML runtime | `00a` | §5.3 step 4 (route A if pip reports a conflict). Don't add a second GraphFrames JAR if one is bundled |
| B8 | Captum on a binary classifier | ✅ error in testing | Explainer model must return **probabilities** (`return_type='probs'`, sigmoid on output) |
| B9 | `to_hetero` fails to convert | ✅ error in testing | The forward argument must be named **`edge_index`** |
| B10 | Explainer "unused tensor" error on hetero graphs | ✅ error in testing | Every edge type must reach the claim output: ≥ 2 layers (M3 has 2) |
| B11 | MLflow logs torch without `+cpu` | ✅ warning in testing | Pass `pip_requirements` (§9.1) |
| B12 | PyGOD stale | 📄 last release Feb 2024 | Implement detectors with PyG (F5) |
| B13 | Package removed from PyPI or mirror | — | Versioned copies in the volume (§9.5) |
| B14 | Pretrained model downloads | C7 | PPMI + SVD embeddings in-house (F9) |

---

## 11. Compute sizing (rough, CPU) ❓[T7]

Example: 5 million nodes and 20 million edges → edge index ≈ 0.3 GB (2 × 20M × 8 bytes); node features ≈ 1.3 GB (64 float32 per node). This fits on the 64 GB driver with room for sampling; mini-batch neighbour sampling keeps training memory bounded. Spark workers do the feature joins; the GNN trains on the driver.

## 12. Asks to IT / InfoSec

1. Remove the CUDA torch 2.15.0 cluster library and GPU leftovers; install route C (§5.3); **dedicated access mode**.
2. Upload rights to the volume (wheels; JARs if Maven Central is blocked).
3. Licence approval for `package_licences_cluster1.csv`; decision on `nvidia-nccl-cu12` (T12).
4. A Unity Catalog schema with write access (snapshot, feature, score tables) and a volume folder for GraphFrames checkpoints.
5. MLflow experiment folder + model registry in Unity Catalog; Databricks Jobs for scoring.
6. Read access to the label source (T2) and the current model's features and test set (T6).
7. Clarify the "no open source" rule (§3) and the rule on downloading pretrained weights (C7).

---

## Sources

Databricks
- Runtime 17.3 LTS (system environment): https://learn.microsoft.com/en-us/azure/databricks/release-notes/runtime/17.3lts
- Runtime 17.3 LTS ML (torch 2.7.0+cpu, bundled libraries): https://learn.microsoft.com/en-us/azure/databricks/release-notes/runtime/17.3lts-ml
- Standard access mode allowlist for Maven/JARs: https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/allowlist
- Library install / access-mode support: https://docs.databricks.com/aws/en/libraries/
- Standard vs dedicated compute (no SparkContext on standard): https://docs.databricks.com/aws/en/jobs/tasks/jar-create

Packages
- PyG wheel index (newest CPU page torch 2.14.0; none for 2.15): https://data.pyg.org/whl/
- torch on PyPI (2.15.0 released 28 Oct 2026): https://pypi.org/project/torch/
- PyG on PyPI (2.8.1, MIT, Python ≥ 3.10): https://pypi.org/project/torch-geometric/
- Captum on PyPI (0.9.0, BSD-3, PyTorch ≥ 2.3): https://pypi.org/project/captum/
- GraphFrames Maven versions: https://repo1.maven.org/maven2/io/graphframes/graphframes-spark4_2.13/ ; Python package: https://pypi.org/project/graphframes-py/
- PyGOD: https://pypi.org/project/pygod/ ; PyOD: https://pypi.org/project/pyod/ ; pytorch-frame: https://pypi.org/project/pytorch-frame/
- NVIDIA DGL 25.08 notes: https://docs.nvidia.com/deeplearning/frameworks/dgl-release-notes/rel-25-08.html
- Kuzu archived: https://www.theregister.com/2025/10/14/kuzudb_abandoned/ ; Neo4j licensing: https://neo4j.com/licensing/

Regulation (summaries, not legal advice)
- IRDAI records localisation: https://digitalpolicyalert.org/event/8796-adopted-irdai-maintenance-of-insurance-records-regulations-2015-including-data-localisation-requirement ; 2025 consolidation: https://www.jsalaw.com/wp-content/uploads/2025/08/JSA-KM-Semi-Annual-Insurance-Compendium-Jan-to-June-2025.pdf
- IRDAI Information and Cyber Security Guidelines 2023: https://www.deloitte.com/in/en/services/consulting/services/risk-regulatory-forensic/irdai-tightens-cyber-net.html
- IRDAI Insurance Fraud Monitoring Framework Guidelines 2025: https://tta.in/?p=12987
- DPDP Rules 2025 phased dates: https://www.amsshardul.com/?p=17621

Method
- GADBench (trees with neighbour features vs GNNs): https://arxiv.org/abs/2306.12251

*The compliance rows summarise public sources; the company's compliance/DPO team has the final word.*
