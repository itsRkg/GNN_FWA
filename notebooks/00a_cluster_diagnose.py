# Databricks notebook source
# MAGIC %md
# MAGIC # 00a · Cluster diagnosis (run BEFORE installing anything)
# MAGIC Answers three questions without importing torch (the CUDA torch 2.15.0 on cluster_1 fails to import):
# MAGIC 1. Is this the **ML runtime** (a runtime torch 2.7.0+cpu ships with it) or standard? See `docs/06` §5.3 step 4.
# MAGIC 2. Where does each package come from: **runtime**, **cluster library** or **notebook** install?
# MAGIC 3. Are GPU-only packages (nvidia-*, triton) present, and does GraphFrames import?

# COMMAND ----------

import os, sys, importlib.util, importlib.metadata as md

print("DATABRICKS_RUNTIME_VERSION:", os.environ.get("DATABRICKS_RUNTIME_VERSION"), " (ends in '-ml' = ML runtime)")
print("Python:", sys.version.split()[0])

def where(path):
    if path is None:
        return "-"
    if "cluster_libraries" in path:
        return "CLUSTER LIBRARY"
    if "/databricks/python" in path:
        return "runtime"
    return "notebook / other"

print("\n%-18s %-12s %-16s %s" % ("package", "version", "comes from", "path"))
for mod, dist in [("torch", "torch"), ("torchvision", "torchvision"), ("xgboost", "xgboost"), ("lightgbm", "lightgbm"),
                  ("shap", "shap"), ("optuna", "optuna"), ("networkx", "networkx"), ("sklearn", "scikit-learn"),
                  ("mlflow", "mlflow-skinny"), ("faker", "faker"), ("torch_geometric", "torch_geometric"),
                  ("pyg_lib", "pyg_lib"), ("captum", "captum")]:
    spec = importlib.util.find_spec(mod)          # finds the package WITHOUT importing it
    try:
        ver = md.version(dist)
    except md.PackageNotFoundError:
        ver = None
    origin = spec.origin if spec else None
    print("%-18s %-12s %-16s %s" % (mod, ver, where(origin), origin))

# Every copy of torch on the path (a runtime copy hidden behind the cluster-library copy = ML runtime)
copies = [p for p in sys.path if p and os.path.isdir(os.path.join(p, "torch"))]
print("\nAll torch copies on sys.path (first one wins):")
for p in copies:
    vers = [d.version for d in md.distributions(path=[p]) if d.metadata["Name"].lower() == "torch"]
    print("  ", p, vers, "<- " + where(p))

gpu = sorted("%s==%s" % (d.metadata["Name"], d.version) for d in md.distributions()
             if d.metadata["Name"].lower().startswith(("nvidia-", "triton")))
print("\nGPU-only packages present:", gpu or "none")
print("  (nvidia-nccl-cu12 ALONE is expected: xgboost 3.x on Linux depends on it. Any other nvidia-* or triton = leftovers of a CUDA torch -> remove)")

try:
    from graphframes import GraphFrame  # noqa: F401
    print("\nGraphFrames import: OK")
except Exception as e:
    print("\nGraphFrames import FAILED:", type(e).__name__, e)

# COMMAND ----------
# MAGIC %md
# MAGIC **How to read it** (`docs/06` §5.3)
# MAGIC - Run this after removing the cluster-library torch 2.15.0 and restarting. Then install **route C**
# MAGIC   (`requirements/requirements-gnnfwa-cluster1-C.txt` + GraphFrames JAR), whatever the runtime type.
# MAGIC - A torch copy under `/databricks/python...` exists → **ML runtime**. Route C replaces that torch in the notebook; this was not tested
# MAGIC   with the ML runtime's torchvision present. If pip reports a conflict, use archived route A (`archive/requirements/requirements-gnnfwa-cluster1-A.txt`).
# MAGIC - Any `nvidia-*` / `triton` package other than `nvidia-nccl-cu12` (which xgboost brings) → remove (cluster Libraries tab → uninstall → restart cluster).
# MAGIC - GraphFrames import should FAIL before the install (cluster_1 has none) and work after it.
