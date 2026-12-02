# 06 · Technical requirements: supervised claim FWA model on our own Databricks cluster

**Version 1.3**, 1 Dec 2026 (Session 8). **v1.3 adds §5.0c: the checked install request for cluster_1 (route C, torch 2.14.0+cpu; why not 2.15; drop xgboost-cpu 3.1.1).** v1.1 added §5.0 (cluster on Runtime 17.3). **v1.2 adds §5.0b: per-package verdict on what is really installed on cluster_1, and the exact steps (remove CUDA torch 2.15 → diagnose → route A or B).**
Companion files (all in the repo):

| File | What it is |
|---|---|
| `notebooks/00a_cluster_diagnose.py` | **Run first on cluster_1**: runtime, where each package comes from, torch copies, GPU leftovers, GraphFrames import (§5.0b) |
| `requirements/cluster1-observed-constraints.txt` | Versions observed on cluster_1; use with `pip -c` (§5.0b) |
| `requirements/requirements-gnnfwa-cluster1-C.txt` (+ `-C-lock.txt`) | **What to install on cluster_1 (recommended): route C, torch 2.14.0+cpu + GraphFrames 0.12.3**, wheels from the volume (§5.0c) |
| `requirements/requirements-gnnfwa-cluster1-A.txt` / `-B.txt` | Tested alternatives: route A (ML runtime's torch 2.7) or B (torch 2.9) (§5.0b) |
| `requirements/package_licences_cluster1.csv` | Licences of the cluster_1 environment, marked existing vs added |
| `requirements/requirements-gnnfwa-dbr17.3ml.txt` | Stock 17.3 LTS ML: the 7 packages to add (§5.0) |
| `requirements/runtime-dbr17.3lts-ml-constraints.txt` | 17.3 LTS ML preinstalled versions; use with `pip -c` |
| `requirements/requirements-gnnfwa-dbr17.3ml-lock.txt` | The 33 packages the add-on installs at most (tested) |
| `requirements/package_licences_dbr17.3ml_additions.csv` | Licences of those 33 |
| `requirements/requirements-gnnfwa.txt` | Full install list for a **standard 18 LTS** cluster: direct dependencies, every version pinned |
| `requirements/runtime-dbr18lts-constraints.txt` | Versions the Databricks runtime already ships; used with `pip -c` so we never change them |
| `requirements/requirements-gnnfwa-lock.txt` | Full tested lock (117 packages incl. transitive) |
| `requirements/package_licences.csv` | Licence of every package in the lock (for compliance) |
| `notebooks/00_env_check.py` | Databricks notebook: 11 PASS/FAIL checks covering every technical step the models need |
| `docs/07_model_build_blueprint.md` | How each model is built (features, training, batching) |

**How to read this doc**
- Compliance / InfoSec: §3, §6, §8.1, §13, `package_licences.csv`.
- Platform / cluster admin: §5, §8, §9, §13.
- Us (build): §6.2–§7, §10, §11.

**Labels used:** ✅ **Tested** = run by us (§9). 📄 **Source** = taken from an official page (linked in Sources). ❓ **[CONFIRM]** = we could not check it from here.

### What changed from v0
1. **No Databricks ML runtime is assumed.** We use our **own cluster**, where we install libraries ourselves. Every library is listed with a pinned version and an install source (§6).
2. **Correction:** v0 cited Runtime **19** versions. Runtime 19 is **not** an LTS release. The current LTS is **18 LTS** (Spark 4.1.0, Python 3.12.3, support until 10 Jun 2029) 📄. The baseline is now 18 LTS (§5).
3. Every version was **installed and run together** in a replica environment: 11/11 checks pass, and the existing B1–B4 pipeline passes (§9) ✅.
4. **Found and fixed in testing:**
   - plain `xgboost` pulls an NVIDIA proprietary-licensed package → use `xgboost-cpu`;
   - `pyg-lib` is not on PyPI and the GNN can't sample without it;
   - `reportlab 5.x` would upgrade the runtime's `pillow` → pinned 4.5.1;
   - Captum, `to_hetero` and MLflow gotchas (§11).
5. Added a **future-experiments register** (§7), **change control** (§10) and **fallbacks for every known blocker** (§11).

---

## 1. Goal (from the manager meeting)

- **Main:** supervised **claim-level** fraud classification with **reasons for each flagged claim**. It must beat the current claims model (~65%, probably recall on fraud labels, bible A24) on the **same test claims, at the same alert volume**.
- **Secondary:** hospital and agent fraud identification.
- **Welcome:** clustering and other soft signals.
- **Reused from the demo:** schema YAML, cleaning, hospital key, ICD tree, hierarchy, six review signals, 360 screens. These become features and evidence (`docs/07` §1).

---

## 2. Open questions

| # | Question | Owner | Why it matters |
|---|---|---|---|
| T1 | What exactly is "65%"? Recall at what number of flagged claims, on which period? | Current model owner | Fair comparison (`docs/07` §3.1) |
| T2 | Where does the fraud label come from (SIU outcome, fraud repudiation, recovery)? Is there a **label/decision date**? | Data owner | Defines the target; the date is needed for time-correct features |
| T3 | Are only investigated claims labelled? What share? | Data owner | Selection bias in training |
| T4 | Fraud rate (labelled set, overall) | Data owner | Class weights, realistic precision |
| T5 | When is a claim scored (pre-auth / intimation / later)? | Business | Which fields are allowed as inputs |
| T6 | Current model's features and algorithm | Current model owner | Rebuild it as M0 |
| T7 | Volumes: claims/year, years of history, hospitals, agents | Data owner | Driver size (§12) |
| T8 | Investigator capacity (claims reviewed / month) | Business | Operating point |
| T9 | Hospital / agent labels (de-empanelment, terminations)? | Data owner | Supervised entity models or roll-ups |
| **T10** | **Which Databricks Runtime version and access mode does our cluster run?** | Platform team | §5: everything is pinned for 18 LTS + dedicated access mode |
| **T11** | **Which of the 4 download hosts can the cluster reach** (PyPI or a mirror, download.pytorch.org, data.pyg.org, Maven Central)? | Platform / InfoSec | §8: online or offline install route |

---

## 3. Compliance constraints

| # | Constraint | Source | Design consequence |
|---|---|---|---|
| C1 | Policy and claim records stay in data centres in India | IRDAI records regulations (2015, consolidated 2025); IRDAI Information & Cyber Security Guidelines 2023 📄 | All data, features, graphs, models and scores stay **inside our Databricks workspace** (Delta tables in Unity Catalog). No external graph server, SaaS or laptop copy |
| C2 | No new servers or services without approval | Company IT | Only our Databricks cluster and jobs. No Neo4j / TigerGraph / PuppyGraph |
| C3 | Only approved software | InfoSec ❓[CONFIRM the actual rule] | Every package is listed with version, source and licence (§6, CSV). **No GPL/AGPL** in the set; two MPL-2.0 packages flagged (§6.3) |
| C4 | Personal data minimisation (DPDP Act 2023, Rules 2025, phased to May 2027) | Legal / DPO ❓[CONFIRM] | Pseudonymised ids in model tables; no names/contacts as features; Unity Catalog grants |
| C5 | Fraud monitoring governance | IRDAI Insurance Fraud Monitoring Framework Guidelines 2025 (in force 1 Apr 2026) 📄 | Output = **ranked review queue with reasons**, never auto-rejection; audit trail per score (model version, feature-set version, inputs, reasons) |
| C6 | CPU only (no GPU) | Cluster | Whole stack is CPU builds (no CUDA packages are installed, ✅ checked) |
| C7 | **No model weights or data downloaded from outside at run time** | InfoSec ❓[CONFIRM] | Nothing in the pinned set downloads models. Experiments needing pretrained weights (e.g. text embeddings) need approval first (§7, F9) |

> **On "Neo4j is not allowed because it's open source":** PyTorch, Spark and most of this stack are also open source. The objection is more likely one of two things. Either Neo4j is a **separate database server** holding a copy of claim data, or its licence: Community is **GPLv3** and Enterprise is **commercial**. Please confirm which, because it decides what else is blocked.

---

## 4. Graph store decision: no graph database

A graph database helps investigators click through a graph. It is **not needed** to build features or train a GNN. For modelling, a graph is **node tables + edge tables** in Delta, loaded into memory in the notebook:
- PyG `HeteroData` for the GNN;
- GraphFrames on Spark for large-scale graph algorithms;
- NetworkX on the driver for smaller projections.

The graph is a rebuildable view, as in bible D7.

| Option | Verdict | Reason |
|---|---|---|
| Delta node/edge tables in Unity Catalog | ✅ Use | Already approved, versioned (time travel), governed, stays in workspace |
| GraphFrames 0.12.3 (Spark library) | ✅ Use | Apache-2.0; Maven JARs on our cluster; ✅ tested on Spark 4.1.0 |
| NetworkX 3.4.2 | ✅ Use | BSD-3; driver-side projections, Louvain, PageRank |
| PyTorch Geometric 2.8.1 | ✅ Use | MIT; heterogeneous GNNs, temporal sampling, explanations; ✅ tested |
| DGL | ❌ | NVIDIA's DGL container notes recommend moving to PyG 📄 |
| Neo4j (any edition) | ❌ | Separate server + copy of data; GPLv3 or commercial |
| Neo4j Virtual Graph / PuppyGraph | ⏸ Later | Commercial engines on top of Delta; still an extra service |
| Kuzu | ❌ | Project archived Oct 2025 📄 |
| BigQuery Graph | ❌ | Other cloud; data would leave our platform |

---

## 5. Platform baseline (our own cluster)

### 5.0 Our actual cluster (from the screenshot, 1 Dec 2026): use this

| Item | Value |
|---|---|
| Cluster | `abhi-prod-analytics-cluster_1` (Azure Databricks) |
| Runtime | 17.3 · Spark 4.0.0 · Scala 2.13. Python 3.12.3 📄. Another cluster, `abhi-prod-analytics-large-cluster`, is shown as **17.3 LTS ML** |
| Driver | Standard_E8as_v4: 64 GB, 8 cores (fits §12) |
| Workers | 2 × Standard_E8as_v4 (128 GB, 16 cores in total) |

**Is it the ML runtime?** Very likely. The screenshot's pip output complains about a torch already being present, and only the ML runtime ships torch (17.3 LTS standard has no torch, LightGBM, XGBoost, SHAP or NetworkX) 📄. ❓[CONFIRM] with the first cell of `00_env_check`: it prints `DATABRICKS_RUNTIME_VERSION`, which ends in `-ml` on ML runtimes.

**What 17.3 LTS ML already has (don't reinstall)** 📄:
- torch 2.7.0+cpu, torchvision 0.22.0+cpu
- LightGBM 4.6.0, XGBoost 3.0.0, SHAP 0.47.1, scikit-learn 1.6.1
- NetworkX 3.4.2, optuna 3.6.1, imbalanced-learn 0.13.0
- mlflow-skinny 3.0.1
- pandas 2.2.3, numpy 2.1.3, scipy 1.15.1, pyarrow 19.0.1, pillow 11.1.0
- matplotlib 3.10.0, plotly 5.24.1, PyYAML 6.0.2
- GraphFrames (bundled JAR `0.8.4-db1`, Python API included)

**Minimum to install: 7 packages** (`requirements/requirements-gnnfwa-dbr17.3ml.txt`):

| Package | Version | Why | Licence |
|---|---|---|---|
| torch_geometric | 2.8.1 | M3/M4 GNN | MIT |
| pyg_lib | **0.5.0+pt27cpu** (newest built for torch 2.7 CPU 📄; from data.pyg.org, not PyPI) | GNN neighbour sampling (required) | MIT |
| captum | 0.9.0 (needs torch ≥ 2.3) | GNN explanations | BSD-3 |
| faker | 40.63.0 | synthetic data (B1) | MIT |
| simple-icd-10 | 2.1.1 | ICD tree | CC0 |
| pyvis | 0.3.2 | graph pictures in HTML | BSD |
| reportlab | 4.5.1 | PDF | BSD |

They bring 26 dependencies (aiohttp, ipython, …), so **33 packages at most** (`requirements-gnnfwa-dbr17.3ml-lock.txt`). Pip skips any the runtime already has. **All permissive** (`package_licences_dbr17.3ml_additions.csv`); offline bundle **20 MB**. `pyg_lib` wheel SHA-256: `fbd5f8db2121170ef4e83a26c68713814e8800e7ad17bc135008d4074a3df305`.

**Install** (first notebook cell, dedicated access mode):

```
%pip install -r /Volumes/<cat>/<schema>/gnn_fwa_libs/requirements-gnnfwa-dbr17.3ml.txt \
     -c /Volumes/<cat>/<schema>/gnn_fwa_libs/runtime-dbr17.3lts-ml-constraints.txt
dbutils.library.restartPython()
```

The constraints file pins the runtime's own versions, so torch etc. can't be changed by mistake.

**Tested on a replica of 17.3 LTS ML** (Python 3.12.3 + the runtime's versions above) ✅:
- the minimal install **only adds** packages: nothing the runtime ships was upgraded, downgraded or removed; `pip check` clean;
- `00_env_check` (profile `dbr17.3-lts-ml`) **11/11 PASS**;
- `run_all.py` 29/29, 16/16, 6/6, HTML + PDF, no warnings.

**Gap:** Databricks' own `0.8.4-db1` GraphFrames build can't be downloaded. Check 11 used the public GraphFrames on Spark 4.0.0 instead: 0.10.1 and 0.12.3 both PASS. `graphframes-py` 0.10.1 pins `nose==1.3.7` (LGPL), **0.12.3 does not**. So if the bundled GraphFrames fails check 11 on the cluster, the fallback is 0.12.3. ❓ Mixing it with the bundled JAR must be tested first.

**Don't (seen in the screenshot):**
- Don't `pip install torch==2.5.1` (or any torch) on this runtime. Plain PyPI torch is the CUDA build (all the `nvidia-*-cu12` + `triton` packages). It also replaces the runtime's torch 2.7.0, which `torchvision 0.22.0` and other ML packages depend on, hence pip's "incompatible" warning.
- To undo a notebook-scoped `%pip install`, detach and re-attach the notebook (notebook-scoped libraries live only in that notebook's session). If it was installed as a **cluster library**, remove it in the cluster's Libraries tab and restart the cluster. ❓ Check which one was used.

**What else runs on this cluster unchanged:** everything in §6.2. M0–M2 use the runtime's LightGBM/XGBoost/SHAP; M3/M4 use runtime torch 2.7.0 + the add-ons. Version differences from the 18 LTS set (torch 2.7 vs 2.9, shap 0.47.1 vs 0.49.1, xgboost 3.0.0 vs 3.1.1, mlflow 3.0.1 vs 3.8.1) were covered by the replica test. The 18 LTS set below stays as the plan for a future runtime upgrade.

### 5.0b What is actually installed on cluster_1 (screenshots, 1 Dec 2026 15:49 and 16:02): verdict per package

Python 3.12.3, Spark 4.0.0. The installed set matches **neither** stock 17.3 LTS ML nor the 18 LTS list: optuna 4.7.0, shap 0.54.1, networkx 3.7, setuptools 84.2.1 and torch 2.15.0 are newer. So some libraries were added or upgraded as **cluster libraries** (torch loads from `/local_disk0/.ephemeral_nfs/cluster_libraries/…`).

"Required" in the screenshot table = the 18 LTS pins of §6.1. A different version there is **not** a problem by itself: what matters is whether the installed version works. Every version below was rebuilt exactly in a replica and tested (✅ = `00_env_check` 11/11 and `run_all.py` 29/29, 16/16, 6/6 + HTML + PDF, `pip check` clean).

| Package | On cluster_1 | Verdict |
|---|---|---|
| numpy 2.1.3, pandas 2.2.3, scikit-learn 1.6.1, lightgbm 4.6.0, imbalanced-learn 0.13.0, plotly 5.24.1, matplotlib 3.10.0, PyYAML 6.0.2, pillow 11.1.0, faker 40.63.0 | same as required | ✅ keep |
| optuna **4.7.0**, shap **0.54.1**, networkx **3.7**, pyarrow 19.0.1, scipy 1.15.1, mlflow-skinny 3.0.1, xgboost 3.0.0, setuptools 84.2.1 | different from the 18 LTS pins | ✅ **keep, don't downgrade.** All tested OK together |
| **torch 2.15.0** | cluster library | ❌ **remove.** (1) It's the **CUDA build**: `import torch` fails with `libtorch_cuda.so: undefined symbol: ncclCommResume` (a CUDA/NCCL library mismatch on a CPU cluster). (2) PyG has **no wheels for torch 2.15 yet**: newest is 2.14 📄, so `pyg_lib` can't be installed next to it. (3) It pulls NVIDIA proprietary packages |
| xgboost 3.0.0 | works | ⚠️ Compliance note: on Linux it depends on `nvidia-nccl-cu12` (NVIDIA proprietary licence; already on the cluster, not added by us). Drop-in alternative **`xgboost-cpu==3.0.0`**: ✅ tested, same results, no NVIDIA package. Only if compliance asks; LightGBM is the main GBDT anyway |
| mlflow (full), xgboost-cpu | "missing" | Not needed: mlflow-skinny 3.0.1 is enough (check 10 ✅); the cluster's xgboost works |
| graphframes / graphframes-py | **missing (confirmed by the user, 1 Dec 2026)** | **Install — required.** Maven `io.graphframes:graphframes-spark4_2.13:0.12.3` (exclude `org.scala-lang:scala-library`) + `graphframes-py==0.12.3` (no required dependencies). ✅ tested on Spark 4.0.0 |
| torch_geometric, pyg_lib, captum, pyvis, reportlab, simple-icd-10 | missing | **Install** (route A or B below) |

**Steps for cluster_1**
1. **Remove** the cluster-library `torch` (and any `nvidia-*` except `nvidia-nccl-cu12`, plus `triton` leftovers from the earlier torch 2.5.1 attempt): cluster → Libraries → uninstall → **restart the cluster**.
2. Run **`notebooks/00a_cluster_diagnose.py`**. It shows the runtime, where each package comes from, every torch copy, and GPU leftovers, without importing torch.
3. Install with the observed-versions constraints file, so nothing that works is changed:
   - **Route A, ML runtime** (a runtime torch 2.7.0+cpu shows up after step 1): install 6 packages, `requirements/requirements-gnnfwa-cluster1-A.txt`: torch_geometric 2.8.1, pyg_lib 0.5.0+pt27cpu, captum 0.9.0, pyvis 0.3.2, reportlab 4.5.1, simple-icd-10 2.1.1. No torch install.
   - **Route B, standard runtime** (no torch left after step 1): the same 6 + **torch 2.9.0+cpu**, with pyg_lib 0.7.0+pt29cpu: `requirements/requirements-gnnfwa-cluster1-B.txt`.

   ```
   %pip install -r requirements-gnnfwa-cluster1-A.txt -c cluster1-observed-constraints.txt   # or -B
   dbutils.library.restartPython()
   ```
4. Run `notebooks/00_env_check.py`. It now **picks the profile from the installed torch** (2.7 → `cluster1-A`, 2.9 → `cluster1-B`), so the version check matches. Then run `notebooks/run_all.py`.

**Rule from now on:** don't add unpinned libraries to the cluster's Libraries tab. "Latest" is how torch 2.15 CUDA arrived. Every addition goes through §10.

**Licences** (`requirements/package_licences_cluster1.csv`, 114 packages, route B environment, each marked "already on cluster" or "added"): no GPL/LGPL/AGPL. MPL-2.0: `certifi`, `tqdm` (already on cluster). Proprietary: only `nvidia-nccl-cu12` via xgboost (already on cluster; see the xgboost row).

### 5.0c Install request for cluster_1 (checked 1 Dec 2026, 17:51): use route C, torch 2.14.0+cpu

A draft request asked for **torch 2.15.0+cpu**, a **pyg_lib "built for torch 2.15.0+cpu"** and **xgboost-cpu 3.1.1**. All three were tested on a replica of the cluster's observed versions:

| Draft item | Result | Fix |
|---|---|---|
| torch 2.15.0+cpu | Installs (exists on the PyTorch CPU index), **but** PyG has published **no pyg_lib for torch 2.15** (newest PyG CPU page = torch 2.14.0 📄). Without pyg_lib the GNN's `NeighborLoader` fails: `ImportError: 'NeighborSampler' requires either 'pyg-lib' or 'torch-sparse'` ✅ tested | Use **torch 2.14.0+cpu** + **pyg_lib 0.9.0+pt214cpu** |
| xgboost-cpu 3.1.1 | ❌ Installs **next to** the cluster's xgboost 3.0.0; both write the same `xgboost` folder. `import xgboost` silently becomes 3.1.1 while pip still lists 3.0.0, and `pip check` doesn't notice. Uninstalling either one later **deletes xgboost entirely** ✅ tested. It also breaks "don't change installed libraries" | **Drop it.** Keep the cluster's xgboost 3.0.0. If compliance wants no NVIDIA package: uninstall xgboost 3.0.0 + nvidia-nccl-cu12 first, then install `xgboost-cpu==3.0.0` (✅ tested drop-in) |
| graphframes-py 0.12.3 + JAR `io.graphframes:graphframes-spark4_2.13:0.12.3` | ✅ works on Spark 4.0.0. **Required**: cluster_1 has no GraphFrames (confirmed 1 Dec 2026). Same version for both. Maven exclusion `org.scala-lang:scala-library`. If Maven Central is blocked, upload 4 JARs to the volume: graphframes-spark4_2.13-0.12.3, graphframes-graphx-spark4_2.13-0.12.3, datasketches-java-6.2.0, datasketches-memory-3.0.2. graphframes-py wheel sha256 `ecf4ab9aa75757c8214d3e80127466042f562227d99bdf30bc5bb708f4160f48` | **add** |
| torch_geometric 2.8.1, captum 0.9.0, simple-icd-10 2.1.1, pyvis 0.3.2, reportlab 4.5.1 | ✅ | keep |

**Route C** (`requirements/requirements-gnnfwa-cluster1-C.txt`), tested ✅:
- only additions: 38 packages incl. dependencies (`requirements-gnnfwa-cluster1-C-lock.txt`); nothing already installed changed; `pip check` clean;
- `00_env_check` 11/11 (profile `cluster1-C`, auto-selected from torch 2.14);
- `run_all.py` 29/29, 16/16, 6/6 + HTML + PDF;
- installs as written with torch and pyg_lib taken from a local wheel folder (standing in for the volume).

torch 2.14's own requirements (setuptools ≥ 77.0.3, sympy ≥ 1.13.3, networkx ≥ 2.5.1, typing-extensions ≥ 4.10) are met by what's on the cluster.

**Wheels for the volume** `/Volumes/abhi_bi_platform_prod/ga/vol_analytics/Risheek/wheels/libs/`:

| File | SHA-256 |
|---|---|
| `torch-2.14.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl` (196 MB) | `a09987c95ec4cffdb6df798d3d641558110a334cfccce22f2f046d83142bc260` |
| `pyg_lib-0.9.0+pt214cpu-cp310-abi3-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` (2.4 MB) | `ee2d43117bda52bf65d6ff0695a44c10552f376ee7cac43e0157b88ed458f10f` |

**Note:** importing PyG 2.8.1 under torch 2.14 prints a harmless `FutureWarning` (`torch.jit.script is deprecated`). It comes from PyG's internals; nothing fails.

**Fallback:** route B (torch 2.9.0+cpu + pyg_lib 0.7.0+pt29cpu, §5.0b) is also fully tested.

### 5.1 Recommended cluster (if a new cluster is created)

| Item | Value | Status |
|---|---|---|
| Databricks Runtime | **18 LTS** (standard, not ML) | 📄 LTS since mid-2026; end of support **10 Jun 2029** |
| Apache Spark | 4.1.0 | 📄 |
| Python | **3.12.3** | 📄; our replica used exactly 3.12.3 ✅ |
| OS / Java / Scala / Delta | Ubuntu 24.04.4 LTS / Zulu 21 / 2.13.16 / Delta Lake 4.2.0 | 📄 |
| Packages the runtime already ships (that we touch) | numpy 2.1.3, pandas 2.2.3, pyarrow 21.0.0, scipy 1.15.3, scikit-learn 1.6.1, matplotlib 3.10.0, plotly 5.24.1, PyYAML 6.0.2, **mlflow-skinny 3.8.1**, setuptools 78.1.1, protobuf 5.29.4, pillow 11.1.0 and others (full list in the constraints file) | 📄 We **keep these exactly** (installed with `-c`); ✅ verified untouched after install |
| Access mode | **Dedicated** (single user / group) | 📄 Standard mode needs an admin allowlist for Maven/JARs and runs Spark Connect (no `SparkContext`/RDD APIs); GraphFrames' checkpointing uses `SparkContext` |
| Compute | CPU only; memory-optimised driver (64–128 GB, see §12) + 2–4 workers for Spark jobs | Sizing to confirm with T7 |
| Storage for libraries / checkpoints | One Unity Catalog **volume**, e.g. `/Volumes/<catalog>/<schema>/gnn_fwa_libs/` (wheels, JARs) and `.../gf_checkpoint/` | ❓[CONFIRM names] |

**Why not Runtime 19?** Not LTS; its end of support is only fixed when it becomes LTS 📄. Its packages also differ (e.g. torch 2.12) from what we tested.

**Why not the ML runtime?** We install everything ourselves. If someone does use 18 LTS **ML**: its bundled versions of torch, LightGBM, XGBoost, SHAP, NetworkX, optuna, imbalanced-learn and mlflow-skinny are the **same** as our pins 📄. But it ships its own older GraphFrames JAR (listed as `0.8.4-db1`), so **don't** add our GraphFrames 0.12.3 on top. Run `00_env_check` to see what you got.

### 5.2 If the cluster runs a different runtime

| Runtime property | Rule |
|---|---|
| Python | Must be **3.10–3.13**: pyg-lib wheels for torch 2.9 CPU exist for cp310–cp313 📄; PyG and Captum need ≥ 3.10 📄 |
| Spark 4.x (Scala 2.13) | GraphFrames artifact `io.graphframes:graphframes-spark4_2.13:<ver>` |
| Spark 3.5.x | Artifact `graphframes-spark3_2.12` or `_2.13` (match the runtime's Scala) 📄 |
| Preinstalled packages | Regenerate `runtime-...-constraints.txt` from that runtime's release notes, re-resolve, re-test |
| Always | Run `00_env_check` and `notebooks/run_all.py`; nothing is "approved" until both pass on the cluster |

---

## 6. Component register

### 6.1 Direct dependencies (pinned)

Used-by codes:
- **D** = data/ETL & snapshot tables
- **I** = insights (Claim/Hospital 360, peer tables, HTML, PDF)
- **G** = graph soft signals
- **M0–M4** = models
- **X** = explanations
- **S** = scoring job
- **F#** = future experiments (§7)

"Check #" refers to `00_env_check` (§9.1).

| # | Component | Pinned version | Licence | Install source | On DBR 18 LTS already? | Used by | Check # |
|---|---|---|---|---|---|---|---|
| 1 | Python | 3.12.3 | PSF | runtime | yes | all | 1 |
| 2 | Apache Spark / PySpark | 4.1.0 | Apache-2.0 | runtime | yes | D, G, S | 11 |
| 3 | numpy | 2.1.3 | BSD-3 | runtime | yes (keep) | all | 1 |
| 4 | pandas | 2.2.3 | BSD-3 | runtime | yes (keep) | D, I, M0–M4 | 1 |
| 5 | pyarrow | 21.0.0 | Apache-2.0 | runtime | yes (keep) | D (Spark↔pandas) | 1 |
| 6 | scipy | 1.15.3 | BSD-3 | runtime | yes (keep) | M1–M4, F | 1 |
| 7 | scikit-learn | 1.6.1 | BSD-3 | runtime | yes (keep) | G (IsolationForest, KMeans, HDBSCAN), calibration, metrics, F | 6 |
| 8 | PyYAML | 6.0.2 | MIT | runtime | yes (keep) | D (schema/config YAML) | 1 |
| 9 | mlflow-skinny | 3.8.1 | Apache-2.0 | runtime | yes (keep) | all models: tracking, registry | 10 |
| 10 | lightgbm | 4.6.0 | MIT | PyPI | no | M0, M1, M2, M4 | 6 |
| 11 | **xgboost-cpu** | 3.1.1 | Apache-2.0 | PyPI | no | M0 (if current model is XGBoost), alt. to LightGBM | 6 |
| 12 | shap | 0.49.1 | MIT | PyPI | no | X (reasons for M1/M2/M4) | 6 |
| 13 | imbalanced-learn | 0.13.0 | MIT | PyPI | no | M1–M2 sampling experiments | 8 |
| 14 | optuna | 3.6.1 | MIT | PyPI | no | hyper-parameter search M1–M4 | 7 |
| 15 | networkx | 3.4.2 | BSD-3 | PyPI | no | I, G (Louvain, PageRank, ego-graphs) | 9 |
| 16 | **torch** | **2.9.0+cpu** | BSD-3 | **download.pytorch.org/whl/cpu** (not plain PyPI) | no | M3, M4 | 4 |
| 17 | torch_geometric (PyG) | 2.8.1 (released 12 Oct 2026 📄) | MIT | PyPI | no | M3, M4, X | 2–5 |
| 18 | **pyg_lib** | **0.7.0+pt29cpu** | MIT (+BSD for one file) | **data.pyg.org only** (not on PyPI ✅ checked) | no | M3 neighbour sampling (**required**, ✅ tested) | 3–4 |
| 19 | captum | 0.9.0 (released 17 Apr 2026 📄) | BSD-3 | PyPI | no | X (GNN attributions) | 5 |
| 20 | graphframes-py | 0.12.3 | Apache-2.0 | PyPI | no | G (Python wrapper) | 11 |
| 21 | GraphFrames JARs | `io.graphframes:graphframes-spark4_2.13:0.12.3` (Maven dir dated 5 Oct 2026 📄); pulls `graphframes-graphx-spark4_2.13:0.12.3`, `org.apache.datasketches:datasketches-java:6.2.0`, `datasketches-memory:3.0.2` ✅ | Apache-2.0 | **Maven Central** | no | G (components, label propagation, PageRank, motifs) | 11 |
| 22 | faker | 40.63.0 | MIT | PyPI | no | synthetic data (dev only) | — (run_all) |
| 23 | simple-icd-10 | 2.1.1 | CC0 (public domain) | PyPI | no | D, I (ICD tree / descriptions) | — (run_all) |
| 24 | setuptools | 78.1.1 | MIT | runtime | yes (keep) | needed by simple-icd-10 | — |
| 25 | plotly | 5.24.1 | MIT | runtime | yes (keep) | I (HTML charts) | — (run_all) |
| 26 | matplotlib | 3.10.0 | PSF-based | runtime | yes (keep) | I (PDF charts); captum dependency | — (run_all) |
| 27 | pyvis | 0.3.2 | BSD-3 | PyPI | no | I (graph pictures in HTML) | — (run_all) |
| 28 | reportlab | **4.5.1** | BSD | PyPI | no | I (PDF) | — (run_all) |

### 6.2 What each stage consumes and produces

| Stage | Reads (Delta tables) | Libraries | Writes | Runs on |
|---|---|---|---|---|
| R0 Label join + time split | raw claim/policy/sourcing tables, label source (T2) | PySpark, pandas, PyYAML | `claim_labels` (claim_id, label, label_known_date, split) | Spark |
| R1 Snapshots / features | raw tables, `claim_labels` | PySpark (+ `src/clean`, `src/insights` logic ported to Spark) | `snap_hospital_m`, `snap_agent_m`, `snap_peer_m`, `claim_features_asof` | Spark |
| Insights (360s, peer tables, HTML/PDF) | snapshot tables, `claim_scores` | pandas, NetworkX, plotly, pyvis, matplotlib, reportlab | HTML / PDF / dashboard tables | driver |
| G Graph soft signals | `nodes_*`, `edges_*` (dated) | GraphFrames, NetworkX, scikit-learn | `snap_community_m`, cluster ids, anomaly scores | Spark + driver |
| M0 Rebuild current model | its feature set (T6) | LightGBM or xgboost-cpu, scikit-learn | MLflow run | driver |
| M1 / M2 GBDT | `claim_features_asof` (feature_set v1 / v2) | LightGBM, scikit-learn, optuna, imbalanced-learn, SHAP | MLflow model + SHAP reasons | driver |
| M3 Hetero GNN | `nodes_*`, `edges_*`, `claim_features_asof` (claim node features) | torch, PyG, pyg-lib, captum | MLflow model + embeddings table | driver (CPU) |
| M4 Hybrid | M2 scores/features + M3 out-of-time embeddings | LightGBM, scikit-learn, SHAP | MLflow model | driver |
| S Scoring job | latest snapshots + registered models | as above | `claim_scores`, `hospital_scores`, `agent_scores` | Databricks Job |

### 6.3 Licence summary (every package in the tested environment: 117 in the lock + pip; from package metadata)

- **No GPL, LGPL or AGPL** in the tested set.
- **No proprietary licences.** The plain `xgboost` wheel on Linux depends on `nvidia-nccl-cu12` (NVIDIA proprietary licence) ✅ found in testing, so we use `xgboost-cpu`, which has no NVIDIA dependency ✅.
- **MPL-2.0** (weak, file-level copyleft): `certifi` and `tqdm`. Both are already **preinstalled on the runtime**, not added by us.
- **Two packages have no licence in their wheel metadata.** Licence confirmed from the project instead:
  - `pyg_lib`: MIT, from the GitHub `LICENSE`;
  - `setuptools`: MIT, from the LICENSE file shipped inside the wheel.
- Full list: `requirements/package_licences.csv`. Columns: package, version, licence, direct dependency, preinstalled on runtime.

---

## 7. Future experiments: covered or not

The rule: a new experiment **reads the same Delta tables** (§6.2) and writes **new** columns, tables or MLflow runs. It never edits existing ones. A new feature set gets a new `feature_set_version`; a new model gets a new MLflow run. So experiments can't break each other or the scoring job.

| # | Experiment | What it needs | Covered by pinned set? | If not / risk |
|---|---|---|---|---|
| F1 | Hyper-parameter search (GBDT, GNN) | optuna | ✅ yes (check 7) | — |
| F2 | Class imbalance: under/over-sampling, focal loss, class weights | imbalanced-learn, torch | ✅ yes (check 8, 4) | No SMOTE on graph data (`docs/07`) |
| F3 | Other GNN layers: GAT, GATv2, HGT, RGCN, graph transformers | torch_geometric | ✅ same package (HGT forward ✅ check 4) | — |
| F4 | Temporal / dynamic GNN (e.g. TGN-style memory) | torch_geometric | ✅ same package (not separately tested) | Run a small test before planning on it |
| F5 | Unsupervised graph anomaly scores (DOMINANT-, CoLA-style) | torch_geometric | ✅ implement with PyG | **PyGOD not recommended**: last release 1.1.0 (Feb 2024), classifiers list Python ≤ 3.11 📄 |
| F6 | More tabular anomaly detectors (ECOD, COPOD) | PyOD | ❌ not in set | PyOD 3.6.9 (BSD-2, Python ≥ 3.9) 📄. Add via §10 |
| F7 | PU learning, weak supervision with rule-based labels | torch, scikit-learn | ✅ own code | Avoid adding a framework unless needed |
| F8 | Per-column tabular encoders (Relational Deep Learning) | pytorch-frame | ❌ not in set | pytorch-frame 0.3.0 (MIT, Python ≥ 3.10) 📄; torch compatibility not stated, so test first (§10) |
| F9 | ICD / procedure text embeddings | sentence-transformers + **pretrained weights download** | ❌ not in set | Needs model weights from outside (C7). Approved alternative now: co-occurrence embeddings (PPMI + SVD with scipy/scikit-learn) ✅ in set |
| F10 | Leiden communities | igraph / leidenalg | ❌ **GPL**, avoid | Use Louvain (NetworkX) or label propagation (GraphFrames) ✅ |
| F11 | CatBoost as another GBDT | catboost | ❌ not in set | Apache-2.0; add via §10 if needed |
| F12 | Graph bigger than driver RAM | — | partial | Spark does features; GNN uses mini-batch sampling (memory bounded). Beyond that: bigger driver, or GPU (new CUDA wheels, new approval) |
| F13 | LLM-written narrative from reason templates | model served inside the workspace | ❌ not in v1 | Only with InfoSec approval; never an outside API |
| F14 | Investigator UI | Databricks dashboards / Apps, or our static HTML | ✅ HTML builder tested; Apps ❓[CONFIRM enabled] | — |

---

## 8. How to install on our cluster

### 8.1 Hosts the cluster must reach (online route) ❓[T11]

| Host | For | Notes |
|---|---|---|
| `pypi.org` / `files.pythonhosted.org` (or the company mirror) | most packages | — |
| `download.pytorch.org/whl/cpu` | `torch==2.9.0+cpu` | Plain PyPI's Linux torch is the CUDA build (large, pulls NVIDIA packages) |
| `data.pyg.org/whl/torch-2.9.0+cpu.html` | `pyg_lib==0.7.0+pt29cpu` | **Not on PyPI** ✅ checked. A PyPI-only mirror will not have it |
| `repo1.maven.org` (Maven Central) | GraphFrames JARs (4 files, §6.1 row 21) | — |

If any host is blocked, use the **offline route** (§8.3). It needs no internet on the cluster.

### 8.2 Online route (notebook-scoped)

First cell of each notebook (or cluster library from the same files in a volume):

```
%pip install -r /Volumes/<cat>/<schema>/gnn_fwa_libs/requirements-gnnfwa.txt -c /Volumes/<cat>/<schema>/gnn_fwa_libs/runtime-dbr18lts-constraints.txt
dbutils.library.restartPython()
```

- **GraphFrames JARs:** cluster → Libraries → Install new → Maven → `io.graphframes:graphframes-spark4_2.13:0.12.3`. On *standard* access mode an admin must allowlist the coordinate first 📄 (another reason for dedicated mode).
- Fresh-install time in testing: about 20 s ✅.

### 8.3 Offline route (wheel bundle in a volume) ✅ tested

On any Linux machine with internet and Python 3.12:

```
pip download -r requirements-gnnfwa.txt -c runtime-dbr18lts-constraints.txt -d wheels \
  --only-binary=:all: --python-version 3.12 --implementation cp \
  --platform manylinux_2_28_x86_64 --platform manylinux_2_27_x86_64 \
  --platform manylinux_2_17_x86_64 --platform manylinux2014_x86_64 --platform linux_x86_64
```

Result in testing: **117 wheels, 453 MB**. Upload `wheels/` to the volume, then on the cluster:

```
%pip install --no-index --find-links /Volumes/<cat>/<schema>/gnn_fwa_libs/wheels \
  -r requirements-gnnfwa.txt -c runtime-dbr18lts-constraints.txt
```

First remove the two `--extra-index-url` / `--find-links` lines at the top of `requirements-gnnfwa.txt`. For the JARs, download the four from Maven Central (§6.1 row 21) and install them as JAR libraries from the volume.

### 8.4 Checksums of the two non-PyPI wheels

| File | SHA-256 |
|---|---|
| `torch-2.9.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl` | `28f6eb31b08180a5c5e98d5bc14eef6909c9f5a1dbff9632c3e02a8773449349` |
| `pyg_lib-0.7.0+pt29cpu-cp312-cp312-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl` | `821a77f744b53201bdf901d0d00b71c2a8830f9d4074e6306232a4bec8b597d7` |

### 8.5 Don'ts

- Don't `pip install torch` without the CPU index (wrong build, NVIDIA packages).
- Don't `pip install xgboost` (pulls the NVIDIA NCCL package); use `xgboost-cpu`.
- Don't install without `-c runtime-...-constraints.txt`. Otherwise pip may upgrade runtime packages such as `pillow` or `protobuf`.
- Don't add a second GraphFrames JAR on an ML runtime that already bundles one.

---

## 9. Verification

### 9.1 `notebooks/00_env_check.py`: run on the cluster first (block R0)

Each check prints PASS or FAIL in a final table and runs in about 1 minute on CPU, on tiny synthetic data. Edit the two settings at the top first: GraphFrames checkpoint folder and MLflow experiment path.

| # | Check | Proves | Protects |
|---|---|---|---|
| 1 | Versions | All pinned versions present; Python 3.10–3.13 | everything |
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

Also run `notebooks/run_all.py` once on the cluster. It covers the insight/report stack (B1–B4 + PDF).

### 9.2 What was tested here (1 Dec 2026)

**Replica environment:**
- Python 3.12.3, Linux x86_64, CPU;
- the runtime's own package versions installed first, then our requirements with `-c` constraints;
- local Spark 4.1.0 on Java 21;
- GraphFrames JARs resolved from Maven Central.

| Test | Result |
|---|---|
| Install requirements with runtime constraints | ✅ resolved; `pip check`: no broken requirements; **all runtime-shipped versions unchanged**; no NVIDIA/CUDA packages |
| `00_env_check` | ✅ **11/11 PASS** |
| Existing pipeline `notebooks/run_all.py` (clean folder) | ✅ B1 29/29, B2 16/16, B3 6/6, HTML and PDF written, no warnings |
| Offline install from the wheel bundle, no index | ✅ installs, `pip check` clean, GNN checks 2–5 PASS |
| Without pyg-lib | ❌ `NeighborLoader` raises ImportError ("requires either 'pyg-lib' or 'torch-sparse'") → pyg-lib is **required** |
| Without pyg-lib, full-batch GNN (no sampling) | ✅ trains → usable fallback (§11) |
| torch-sparse from PyPI as an alternative | ❌ source build fails (no wheel on PyPI) |

**Limits (honest):**
- This was **not run on Databricks itself**.
- Still to prove on the cluster: access mode, Unity Catalog volumes, workspace MLflow, the Maven library install and real data volumes.
- That's why `00_env_check` + `run_all.py` on the cluster is the **first task** of block R0.

---

## 10. Change control (new experiments, upgrades)

1. **The lock file is the truth.** Every MLflow run logs four things:
   - `pip freeze`
   - the runtime version
   - `feature_set_version`
   - the git commit

   When logging a PyTorch model, pass `pip_requirements` pointing to our requirements. MLflow otherwise drops the `+cpu` tag (✅ seen: it logs `torch==2.9.0`), and a reinstall would fetch the CUDA build.
2. **Adding a library** (e.g. F6, F8, F11):
   - (a) licence: no GPL/AGPL/proprietary without InfoSec approval;
   - (b) source: on PyPI or the approved mirror? If not, plan the wheel route;
   - (c) a wheel exists for Python 3.12 + manylinux x86_64;
   - (d) it resolves with `-c runtime-...-constraints.txt` (no runtime package changes) and with torch 2.9.0;
   - (e) add it to `requirements-gnnfwa.txt`, regenerate the lock and licence CSV;
   - (f) add a check to `00_env_check`;
   - (g) rerun both notebooks;
   - (h) note it in the handover.
3. **torch, torch_geometric and pyg_lib move together.** The pyg-lib wheel is built per torch version (`pt29cpu`).
4. **Upgrade only when the runtime LTS changes or for a security fix.**
   - Do it on a separate cluster.
   - Rerun `00_env_check`, `run_all.py` and a model regression (same test month: metrics and score correlation vs the previous model).
5. **Keep a versioned wheel bundle per release** in the volume (`.../wheels/2026-12-01/`). A mirror outage or a removed package then can't stop a retrain.

---

## 11. Known blockers and fallbacks

| # | Risk | Evidence | Fallback |
|---|---|---|---|
| B1 | `pyg-lib` not obtainable (not on PyPI; host blocked) | ✅ tested: sampling fails without it | (1) Offline wheel bundle (§8.3, tested). (2) **Full-batch** GNN training without sampling (✅ tested). Time-correctness then comes from monthly as-of snapshot graphs instead of temporal sampling. Fine if the graph fits in driver RAM (§12). (3) Ship M2/M4-without-GNN |
| B2 | torch from plain PyPI | Linux wheel is the CUDA build | CPU index or wheel bundle |
| B3 | NVIDIA proprietary package via `xgboost` | ✅ found in metadata | `xgboost-cpu` (✅ tested) or LightGBM only |
| B4 | Library would upgrade a runtime package | ✅ found: reportlab 5.x needs pillow ≥ 13 | `-c` constraints; reportlab pinned 4.5.1 (✅ tested) |
| B5 | Standard access mode | 📄 Maven allowlist; no `SparkContext` | Dedicated access mode. Otherwise get the allowlist entry. For components/LPA, fall back to NetworkX on the driver or iterative Spark SQL joins |
| B6 | Maven Central blocked | — | Download the 4 JARs (§6.1 row 21) and install from the volume |
| B7 | Cluster on a different runtime / Python | — | §5.2 rules; regenerate constraints; rerun checks |
| B8 | Captum on a binary classifier | ✅ error in testing | Model passed to the explainer must return **probabilities** (`return_type='probs'`, sigmoid on output) |
| B9 | `to_hetero` silently fails to convert | ✅ error in testing | The module's forward argument must be named **`edge_index`** |
| B10 | Explainer "unused tensor" error on hetero graphs | ✅ error in testing | Every edge type must reach the claim output: use ≥ 2 layers (M3 does) or explain node features only |
| B11 | MLflow logs `torch==2.9.0` without `+cpu` | ✅ warning in testing | Pass `pip_requirements` when logging (§10.1) |
| B12 | PyGOD stale | 📄 last release Feb 2024 | Implement detectors with PyG (F5) |
| B13 | Package removed from PyPI or mirror later | — | Versioned wheel bundle (§10.5) |
| B14 | Pretrained model downloads | C7 | PPMI + SVD embeddings in-house (F9) |

---

## 12. Compute sizing (rough, CPU) ❓[T7]

Example: 5 million nodes and 20 million edges.
- Edge index: about 0.3 GB (2 × 20M × 8 bytes).
- Node features: about 1.3 GB (64 float32 features per node).

This fits on one memory-optimised driver (64–128 GB) with room for sampling. Mini-batch neighbour sampling keeps training memory bounded. Spark workers do the feature joins; the GNN trains on the driver.

---

## 13. Asks to IT / InfoSec (checklist)

1. Runtime **18 LTS** (or tell us the runtime: T10), CPU, **dedicated access mode**, memory-optimised driver.
2. Network route for the 4 hosts in §8.1, **or** permission to upload the wheel bundle + 4 JARs to a Unity Catalog volume (T11).
3. Licence approval for the set in `package_licences.csv`. Points to note: 2 MPL-2.0 packages (preinstalled on the runtime); no GPL; no proprietary.
4. A Unity Catalog schema with write access (snapshot, feature, score tables) and a volume for libraries and checkpoints.
5. MLflow experiment folder + model registry in Unity Catalog.
6. Databricks Jobs for scheduled scoring.
7. Read access to the label source (T2) and the current model's features and test set (T6).
8. Clarify the "no open source" rule (§3 note) and the rule on downloading pretrained model weights (C7).
9. (Optional) Databricks Apps for an investigator UI.

---

## Sources

Databricks
- **Our cluster, Runtime 17.3 LTS (system environment, preinstalled libraries):** https://learn.microsoft.com/en-us/azure/databricks/release-notes/runtime/17.3lts
- **Runtime 17.3 LTS ML (torch 2.7.0+cpu, LightGBM, XGBoost, SHAP, NetworkX, GraphFrames JAR):** https://learn.microsoft.com/en-us/azure/databricks/release-notes/runtime/17.3lts-ml
- pyg-lib wheels for torch 2.7.0 CPU (0.5.0 newest): https://data.pyg.org/whl/torch-2.7.0+cpu.html
- PyG wheel index (newest CPU page = torch 2.14.0; none for 2.15): https://data.pyg.org/whl/
- torch 2.15.0 on PyPI (released 28 Oct 2026): https://pypi.org/project/torch/
- Databricks Runtime versions, LTS and end-of-support dates: https://docs.databricks.com/aws/en/release-notes/runtime/
- Databricks Runtime 18 LTS (system environment, preinstalled Python libraries): https://docs.databricks.com/aws/en/release-notes/runtime/18
- Databricks Runtime 18 LTS for ML (bundled library versions, GraphFrames JAR): https://docs.databricks.com/aws/en/release-notes/runtime/18ml
- Standard access mode allowlist for Maven/JARs: https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/allowlist
- Library install / access-mode support: https://docs.databricks.com/aws/en/libraries/ and https://docs.databricks.com/aws/en/libraries/package-repositories
- Standard vs dedicated compute (Spark Connect, no SparkContext/RDD on standard): https://docs.databricks.com/aws/en/jobs/tasks/jar-create

Packages
- PyG on PyPI (2.8.1, 12 Oct 2026, MIT, Python ≥ 3.10): https://pypi.org/project/torch-geometric/
- PyG installation (wheel matrix per torch version): https://pytorch-geometric.readthedocs.io/en/2.8.0/install/installation.html
- pyg-lib / torch-scatter / torch-sparse wheels for torch 2.9.0 CPU: https://data.pyg.org/whl/torch-2.9.0+cpu.html
- pyg-lib licence: https://github.com/pyg-team/pyg-lib/blob/master/LICENSE
- Captum on PyPI (0.9.0, 17 Apr 2026, BSD-3, PyTorch ≥ 2.3): https://pypi.org/project/captum/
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
