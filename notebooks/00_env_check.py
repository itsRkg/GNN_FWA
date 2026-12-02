# Databricks notebook source
# MAGIC %md
# MAGIC # 00 · Environment check for GNN_FWA (supervised claim FWA)
# MAGIC Runs every technical step the models need, on tiny synthetic data, in about 1-3 minutes on CPU.
# MAGIC Run it (1) once after the cluster is set up, (2) after any library or runtime change, (3) before starting a new experiment.
# MAGIC Every check prints PASS / FAIL. Anything FAIL means a later block would stop: fix it before building.
# MAGIC No real data is touched.

# COMMAND ----------

import importlib, os, platform, sys, time, traceback

# ---- Settings: edit for your workspace -------------------------------------------------------
# GraphFrames needs a checkpoint folder. On Databricks use a Unity Catalog volume you can write to,
# e.g. "/Volumes/<catalog>/<schema>/<volume>/gf_checkpoint".
GF_CHECKPOINT_DIR = os.environ.get("GF_CHECKPOINT_DIR", "/tmp/gf_ckpt")
# MLflow experiment for the check run (Databricks workspace path).
ENV_CHECK_EXPERIMENT = os.environ.get("ENV_CHECK_EXPERIMENT", "/Shared/gnn_fwa_env_check")
# ----------------------------------------------------------------------------------------------

RESULTS = []

def check(name, fn):
    t0 = time.time()
    try:
        info = fn()
        RESULTS.append((name, "PASS", info or "", round(time.time() - t0, 1)))
    except Exception as e:  # report and keep going, so one failure does not hide others
        RESULTS.append((name, "FAIL", "%s: %s" % (type(e).__name__, e), round(time.time() - t0, 1)))
        traceback.print_exc()

# Version profiles (docs/06). PROFILE picks the set this cluster should match.
# "cluster1-C": our cluster_1 + route C (torch 2.14.0+cpu + GraphFrames 0.12.3) = THE plan (docs/06 §5). Chosen automatically from torch.
# "cluster1-A" / "cluster1-B": tested alternative routes A / B for cluster_1 (archive/requirements/)
# "dbr17.3-lts-ml": stock Runtime 17.3 LTS ML + archive/requirements/requirements-gnnfwa-dbr17.3ml.txt
# "dbr18-lts":      new Runtime 18 LTS cluster + archive/requirements/requirements-gnnfwa.txt
# None = only check that it imports (e.g. GraphFrames bundled with the ML runtime has no version attribute).
def _auto_profile():
    # Pick the profile from the installed torch version WITHOUT importing torch (a broken torch would crash here).
    import importlib.metadata as _md
    try:
        tv = _md.version("torch")
    except _md.PackageNotFoundError:
        return "cluster1-A"
    if tv.startswith("2.7"):
        return "cluster1-A"          # route A: the ML runtime's torch 2.7.0+cpu (archived alternative)
    if tv.startswith("2.9"):
        return "cluster1-B"          # route B: torch 2.9.0+cpu (archived alternative)
    if tv.startswith("2.14"):
        return "cluster1-C"          # route C: torch 2.14.0+cpu (docs/06 §5) = the plan
    return "cluster1-A"              # anything else (e.g. torch 2.15 CUDA) -> check 1 will FAIL and say so

PROFILE = os.environ.get("GNN_FWA_PROFILE") or _auto_profile()
PROFILES = {
    "dbr17.3-lts-ml": {
        "torch": "2.7.0", "torch_geometric": "2.8.1", "pyg_lib": "0.5.0", "captum": "0.9.0",
        "lightgbm": "4.6.0", "xgboost": "3.0.0", "shap": "0.47.1", "sklearn": "1.6.1",
        "networkx": "3.4.2", "optuna": "3.6.1", "imblearn": "0.13.0",
        "numpy": "2.1.3", "pandas": "2.2.3", "scipy": "1.15.1", "pyarrow": "19.0.1", "yaml": "6.0.2",
        "mlflow": "3.0.1", "plotly": "5.24.1", "matplotlib": "3.10.0", "reportlab": "4.5.1",
        "graphframes": None,
    },
    "cluster1-B": {   # cluster_1 as observed 1 Dec 2026 + torch 2.9.0+cpu route (archived alternative)
        "torch": "2.9.0", "torch_geometric": "2.8.1", "pyg_lib": "0.7.0", "captum": "0.9.0",
        "lightgbm": "4.6.0", "xgboost": "3.0.0", "shap": "0.54.1", "sklearn": "1.6.1",
        "networkx": "3.7", "optuna": "4.7.0", "imblearn": "0.13.0",
        "numpy": "2.1.3", "pandas": "2.2.3", "scipy": "1.15.1", "pyarrow": "19.0.1", "yaml": "6.0.2",
        "mlflow": "3.0.1", "plotly": "5.24.1", "matplotlib": "3.10.0", "reportlab": "4.5.1",
        "graphframes": None,
    },
    "cluster1-A": {   # cluster_1 as observed + the ML runtime's own torch 2.7.0+cpu route (archived alternative)
        "torch": "2.7.0", "torch_geometric": "2.8.1", "pyg_lib": "0.5.0", "captum": "0.9.0",
        "lightgbm": "4.6.0", "xgboost": "3.0.0", "shap": "0.54.1", "sklearn": "1.6.1",
        "networkx": "3.7", "optuna": "4.7.0", "imblearn": "0.13.0",
        "numpy": "2.1.3", "pandas": "2.2.3", "scipy": "1.15.1", "pyarrow": "19.0.1", "yaml": "6.0.2",
        "mlflow": "3.0.1", "plotly": "5.24.1", "matplotlib": "3.10.0", "reportlab": "4.5.1",
        "graphframes": None,
    },
    "cluster1-C": {   # cluster_1 as observed + route C: torch 2.14.0+cpu + GraphFrames 0.12.3 (docs/06 §5)
        "torch": "2.14.0", "torch_geometric": "2.8.1", "pyg_lib": "0.9.0", "captum": "0.9.0",
        "lightgbm": "4.6.0", "xgboost": "3.0.0", "shap": "0.54.1", "sklearn": "1.6.1",
        "networkx": "3.7", "optuna": "4.7.0", "imblearn": "0.13.0",
        "numpy": "2.1.3", "pandas": "2.2.3", "scipy": "1.15.1", "pyarrow": "19.0.1", "yaml": "6.0.2",
        "mlflow": "3.0.1", "plotly": "5.24.1", "matplotlib": "3.10.0", "reportlab": "4.5.1",
        "graphframes": "0.12.3",   # cluster_1 has no GraphFrames -> we install 0.12.3
    },
    "dbr18-lts": {
        "torch": "2.9.0", "torch_geometric": "2.8.1", "pyg_lib": "0.7.0", "captum": "0.9.0",
        "lightgbm": "4.6.0", "xgboost": "3.1.1", "shap": "0.49.1", "sklearn": "1.6.1",
        "networkx": "3.4.2", "optuna": "3.6.1", "imblearn": "0.13.0",
        "numpy": "2.1.3", "pandas": "2.2.3", "scipy": "1.15.3", "pyarrow": "21.0.0", "yaml": "6.0.2",
        "mlflow": "3.8.1", "plotly": "5.24.1", "matplotlib": "3.10.0", "reportlab": "4.5.1",
        "graphframes": "0.12.3",
    },
}
EXPECTED = PROFILES[PROFILE]

def versions():
    out = ["profile " + PROFILE, "runtime " + os.environ.get("DATABRICKS_RUNTIME_VERSION", "not Databricks"),
           "python " + platform.python_version()]
    bad = []
    for mod, want in EXPECTED.items():
        try:
            m = importlib.import_module(mod)
            got = getattr(m, "__version__", "?")
            out.append("%s %s" % (mod, got))
            if want is not None and not str(got).startswith(want):
                bad.append("%s %s (expected %s)" % (mod, got, want))
        except Exception as e:
            bad.append("%s missing (%s)" % (mod, type(e).__name__))
    print("\n".join(out))
    if bad:
        raise RuntimeError("; ".join(bad))
    major, minor = sys.version_info[:2]
    if not (3, 10) <= (major, minor) <= (3, 13):
        raise RuntimeError("Python %d.%d outside 3.10-3.13 (pyg-lib wheels)" % (major, minor))
    return "all pinned versions present"

check("1 versions", versions)

# COMMAND ----------
# Synthetic heterogeneous graph: claims with time, members, hospitals, agents.

import numpy as np
import torch

def make_graph(seed=0, n_claim=3000, n_member=1200, n_hosp=60, n_agent=120, d=16):
    from torch_geometric.data import HeteroData
    import torch_geometric.transforms as T
    g = torch.Generator().manual_seed(seed)
    data = HeteroData()
    data["claim"].x = torch.randn(n_claim, d, generator=g)
    data["claim"].time = torch.randint(0, 720, (n_claim,), generator=g)        # day number
    data["member"].x = torch.randn(n_member, 4, generator=g)
    data["hospital"].x = torch.randn(n_hosp, 4, generator=g)
    data["agent"].x = torch.randn(n_agent, 4, generator=g)
    for nt in ["member", "hospital", "agent"]:                                  # static entities
        data[nt].time = torch.zeros(data[nt].num_nodes, dtype=torch.long)
    hosp = torch.randint(0, n_hosp, (n_claim,), generator=g)
    agent = torch.randint(0, n_agent, (n_claim,), generator=g)
    member = torch.randint(0, n_member, (n_claim,), generator=g)
    cid = torch.arange(n_claim)
    data["claim", "at", "hospital"].edge_index = torch.stack([cid, hosp])
    data["claim", "via", "agent"].edge_index = torch.stack([cid, agent])
    data["claim", "for", "member"].edge_index = torch.stack([cid, member])
    # label: planted signal from hospital + own features, ~8% positives
    risky_h = (hosp % 10 == 0).float()
    logit = 1.5 * risky_h + data["claim"].x[:, 0] - 2.8
    data["claim"].y = (torch.rand(n_claim, generator=g) < torch.sigmoid(logit)).long()
    data = T.ToUndirected()(data)                                              # adds reverse edges
    return data

def graph_ok():
    data = make_graph()
    data.validate()
    return "%d node types, %d edge types, %.1f%% positives" % (
        len(data.node_types), len(data.edge_types), 100 * data["claim"].y.float().mean())

check("2 HeteroData build", graph_ok)

# COMMAND ----------
# Temporal neighbour sampling: every sampled claim must be no newer than its seed claim.

def temporal_loader():
    from torch_geometric.loader import NeighborLoader
    data = make_graph()
    seeds = torch.arange(0, 1000)
    loader = NeighborLoader(
        data, input_nodes=("claim", seeds), input_time=data["claim"].time[seeds],
        time_attr="time", temporal_strategy="last",
        num_neighbors={et: [15, 10] for et in data.edge_types},
        batch_size=256, shuffle=True)
    n_batches, checked = 0, 0
    for b in loader:
        n_batches += 1
        seed_time = b["claim"].time[: b["claim"].batch_size]
        node_seed = b["claim"].batch                       # which seed each sampled claim belongs to
        t = b["claim"].time
        assert bool((t <= seed_time[node_seed]).all()), "future claim leaked into a seed's subgraph"
        checked += t.numel()
    return "%d batches, %d sampled claim nodes all <= seed time" % (n_batches, checked)

check("3 temporal NeighborLoader (no future leak)", temporal_loader)

# COMMAND ----------
# Hetero GNN (GraphSAGE via to_hetero) trains on CPU; HGT forward works.

def train_gnn():
    import torch.nn.functional as F
    from torch_geometric.nn import SAGEConv, to_hetero, HGTConv, Linear
    from torch_geometric.loader import NeighborLoader
    torch.manual_seed(0)
    data = make_graph()

    class Enc(torch.nn.Module):
        def __init__(self, h=32):
            super().__init__()
            self.c1 = SAGEConv((-1, -1), h)
            self.c2 = SAGEConv((-1, -1), h)
            self.out = Linear(-1, 1)
        def forward(self, x, edge_index):
            x = self.c1(x, edge_index).relu()
            x = self.c2(x, edge_index).relu()
            return self.out(x)

    model = to_hetero(Enc(), data.metadata(), aggr="mean")
    train_idx, val_idx = torch.arange(0, 2400), torch.arange(2400, 3000)
    mk = lambda idx, sh: NeighborLoader(
        data, input_nodes=("claim", idx), input_time=data["claim"].time[idx], time_attr="time",
        num_neighbors={et: [10, 5] for et in data.edge_types}, batch_size=256, shuffle=sh)
    tr, va = mk(train_idx, True), mk(val_idx, False)
    with torch.no_grad():                                   # initialise lazy layers
        b = next(iter(tr)); model(b.x_dict, b.edge_index_dict)
    pos = data["claim"].y[train_idx].float().mean()
    lossf = torch.nn.BCEWithLogitsLoss(pos_weight=(1 - pos) / pos)
    opt = torch.optim.Adam(model.parameters(), lr=1e-2)
    for epoch in range(3):
        for b in tr:
            opt.zero_grad()
            out = model(b.x_dict, b.edge_index_dict)["claim"][: b["claim"].batch_size].squeeze(-1)
            loss = lossf(out, b["claim"].y[: b["claim"].batch_size].float())
            loss.backward(); opt.step()
    from sklearn.metrics import average_precision_score
    ys, ps = [], []
    with torch.no_grad():
        for b in va:
            out = model(b.x_dict, b.edge_index_dict)["claim"][: b["claim"].batch_size].squeeze(-1)
            ys.append(b["claim"].y[: b["claim"].batch_size]); ps.append(out.sigmoid())
    ap = average_precision_score(torch.cat(ys).numpy(), torch.cat(ps).numpy())
    # HGT forward pass on the full graph (attention per relation)
    hgt = HGTConv(-1, 32, data.metadata(), heads=2)
    with torch.no_grad():
        o = hgt(data.x_dict, data.edge_index_dict)
    assert o["claim"].shape == (data["claim"].num_nodes, 32)
    return "SAGE val PR-AUC %.3f (base rate %.3f); HGT forward OK; final loss %.3f" % (
        ap, float(data["claim"].y[val_idx].float().mean()), loss.item())

check("4 hetero GNN train (SAGE) + HGT forward", train_gnn)

# COMMAND ----------
# GNN explanations: PyG Explainer + CaptumExplainer (Integrated Gradients) on a hetero model.

def explain_gnn():
    from torch_geometric.nn import SAGEConv, to_hetero, Linear
    from torch_geometric.explain import Explainer, CaptumExplainer
    torch.manual_seed(0)
    data = make_graph(n_claim=400, n_member=200, n_hosp=20, n_agent=30)

    class Enc(torch.nn.Module):
        def __init__(self, h=16):
            super().__init__()
            # 2 layers like M3: every edge type then reaches the claim output
            self.c1 = SAGEConv((-1, -1), h); self.c2 = SAGEConv((-1, -1), h); self.out = Linear(-1, 1)
        def forward(self, x, edge_index):
            x = self.c1(x, edge_index).relu()
            return self.out(self.c2(x, edge_index).relu())

    model = to_hetero(Enc(), data.metadata(), aggr="mean")
    with torch.no_grad():
        model(data.x_dict, data.edge_index_dict)

    class ClaimOnly(torch.nn.Module):          # explainer needs a single output tensor
        def __init__(self, m): super().__init__(); self.m = m
        def forward(self, x_dict, edge_index_dict):
            return self.m(x_dict, edge_index_dict)["claim"].sigmoid()   # Captum needs probabilities

    explainer = Explainer(
        model=ClaimOnly(model), algorithm=CaptumExplainer("IntegratedGradients"),
        explanation_type="model", node_mask_type="attributes", edge_mask_type="object",
        model_config=dict(mode="binary_classification", task_level="node", return_type="probs"))
    exp = explainer(data.x_dict, data.edge_index_dict, index=torch.tensor([5]))
    top = {nt: float(exp[nt].node_mask.abs().sum()) for nt in exp.node_types if "node_mask" in exp[nt]}
    return "attribution mass per node type: " + ", ".join("%s=%.3g" % kv for kv in top.items())

check("5 Captum explainer on hetero GNN", explain_gnn)

# COMMAND ----------
# Tabular side: LightGBM + XGBoost + SHAP reasons + calibration + soft signals + HPO.

def tabular():
    import pandas as pd, lightgbm as lgb, xgboost as xgb, shap
    from sklearn.ensemble import IsolationForest
    from sklearn.cluster import HDBSCAN, KMeans
    from sklearn.isotonic import IsotonicRegression
    from sklearn.metrics import average_precision_score
    rng = np.random.default_rng(0)
    n = 5000
    X = pd.DataFrame({
        "days_since_inception": rng.integers(0, 365, n),
        "amount_ratio_peer": rng.lognormal(0, 0.4, n),
        "hosp_cost_index_icd": rng.lognormal(0, 0.2, n),
        "agent_hosp_lift_shrunk": rng.lognormal(0, 0.5, n),
        "nondisclosure_flag": rng.integers(0, 2, n),
        "business_type": pd.Categorical(rng.choice(["new", "renewal", "port"], n)),
    })
    logit = -3 + 1.2 * (X.days_since_inception < 60) + 0.8 * np.log(X.agent_hosp_lift_shrunk) + X.nondisclosure_flag
    y = (rng.random(n) < 1 / (1 + np.exp(-logit))).astype(int)
    tr, va = slice(0, 3500), slice(3500, n)
    spw = (1 - y[tr].mean()) / y[tr].mean()
    m = lgb.LGBMClassifier(n_estimators=200, learning_rate=0.05, num_leaves=31,
                           scale_pos_weight=spw, verbose=-1)
    m.fit(X[tr], y[tr], eval_set=[(X[va], y[va])], callbacks=[lgb.early_stopping(20, verbose=False)])
    p = m.predict_proba(X[va])[:, 1]
    sv = shap.TreeExplainer(m).shap_values(X[va])
    sv = sv[1] if isinstance(sv, list) else sv
    top_reason = X.columns[np.abs(sv).mean(0).argmax()]
    iso = IsotonicRegression(out_of_bounds="clip").fit(p, y[va])
    xm = xgb.XGBClassifier(n_estimators=100, tree_method="hist", enable_categorical=True,
                           scale_pos_weight=spw).fit(X[tr], y[tr])
    num = X.select_dtypes("number")
    IsolationForest(random_state=0).fit(num[tr]).score_samples(num[va])
    HDBSCAN(min_cluster_size=50).fit(num.iloc[:1000]); KMeans(4, n_init=3, random_state=0).fit(num)
    return "LGBM PR-AUC %.3f, XGB PR-AUC %.3f, top SHAP feature '%s', isotonic + IForest + HDBSCAN OK" % (
        average_precision_score(y[va], p), average_precision_score(y[va], xm.predict_proba(X[va])[:, 1]),
        top_reason)

check("6 LightGBM/XGBoost + SHAP + calibration + soft signals", tabular)

def hpo():
    import optuna
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    s = optuna.create_study(direction="maximize")
    s.optimize(lambda t: -(t.suggest_float("x", -2, 2) - 0.5) ** 2, n_trials=10)
    return "optuna best x=%.2f" % s.best_params["x"]

check("7 optuna HPO", hpo)

def imbalance():
    from imblearn.under_sampling import RandomUnderSampler
    Xr = np.random.default_rng(0).normal(size=(1000, 3)); yr = (np.arange(1000) < 50).astype(int)
    Xs, ys = RandomUnderSampler(random_state=0).fit_resample(Xr, yr)
    return "undersampled to %d rows" % len(ys)

check("8 imbalanced-learn", imbalance)

# COMMAND ----------
# NetworkX: Louvain on an agent-hospital projection (soft signal).

def nx_louvain():
    import networkx as nx
    G = nx.Graph()
    rng = np.random.default_rng(0)
    for a in range(200):
        for h in rng.choice(40, 3, replace=False):
            G.add_edge("A%d" % a, "H%d" % h, weight=float(rng.integers(1, 10)))
    comms = nx.community.louvain_communities(G, weight="weight", seed=0)
    pr = nx.pagerank(G, weight="weight")
    return "%d communities, PageRank on %d nodes" % (len(comms), len(pr))

check("9 NetworkX Louvain + PageRank", nx_louvain)

# COMMAND ----------
# MLflow: log params/metrics and a PyTorch model artefact (local or workspace tracking).

def mlflow_ok():
    import mlflow, tempfile
    if "DATABRICKS_RUNTIME_VERSION" not in os.environ:
        mlflow.set_tracking_uri("file:" + tempfile.mkdtemp())   # local test only; Databricks uses its own tracking
    mlflow.set_experiment(ENV_CHECK_EXPERIMENT if "DATABRICKS_RUNTIME_VERSION" in os.environ else "env_check")
    with mlflow.start_run(run_name="env_check") as r:
        mlflow.log_param("check", "env"); mlflow.log_metric("ok", 1.0)
        mlflow.pytorch.log_model(torch.nn.Linear(2, 1), name="tiny_model")
    return "run %s logged with a torch model" % r.info.run_id[:8]

check("10 MLflow tracking + torch model logging", mlflow_ok)

# COMMAND ----------
# GraphFrames on Spark: connected components, label propagation, PageRank.
# On Databricks `spark` already exists. Locally we start one with the Maven package.

def graphframes_ok():
    import os
    try:
        spark  # noqa: F821  (Databricks provides it)
        sp = spark  # noqa: F821
    except NameError:
        from pyspark.sql import SparkSession
        os.environ.setdefault("PYSPARK_PYTHON", sys.executable)   # local only: workers use the same Python
        sp = (SparkSession.builder.master("local[2]")
              .config("spark.jars.packages", os.environ.get("GF_PKG", "io.graphframes:graphframes-spark4_2.13:0.12.3"))
              .config("spark.sql.shuffle.partitions", "4").getOrCreate())
    from graphframes import GraphFrame
    # connectedComponents needs a checkpoint dir. This uses SparkContext, which exists on DEDICATED access mode
    # clusters but not on STANDARD (Spark Connect) ones -> a failure here usually means the access mode is wrong.
    sp.sparkContext.setCheckpointDir(GF_CHECKPOINT_DIR)
    v = sp.createDataFrame([("C%d" % i,) for i in range(50)] + [("H%d" % i,) for i in range(5)], ["id"])
    e = sp.createDataFrame([("C%d" % i, "H%d" % (i % 5)) for i in range(50)], ["src", "dst"])
    g = GraphFrame(v, e)
    cc = g.connectedComponents().select("component").distinct().count()
    lpa = g.labelPropagation(maxIter=3).select("label").distinct().count()
    pr = g.pageRank(resetProbability=0.15, maxIter=3).vertices.count()
    return "spark %s; components=%d, LPA labels=%d, PageRank rows=%d" % (sp.version, cc, lpa, pr)

check("11 GraphFrames (Spark)", graphframes_ok)

# COMMAND ----------

print("\n%-55s %-5s %6s  %s" % ("CHECK", "RESULT", "SEC", "INFO"))
for name, res, info, sec in RESULTS:
    print("%-55s %-5s %6s  %s" % (name, res, sec, info))
n_fail = sum(r[1] == "FAIL" for r in RESULTS)
print("\n%d/%d checks passed" % (len(RESULTS) - n_fail, len(RESULTS)))
