# Databricks notebook source
# MAGIC %md
# MAGIC # GNN_FWA: run everything end-to-end
# MAGIC generate (synthetic) -> clean -> graph -> insights -> static HTML -> PDF report (+ checks after each step).
# MAGIC On real data: set `source: real` in `config/settings.yaml` and skip the generate cell.
# MAGIC Only pip-installable libraries are used (bible §4).

# COMMAND ----------

# MAGIC %pip install pyyaml faker==40.63.0 simple-icd-10==2.1.1 setuptools networkx plotly pyvis matplotlib reportlab

# COMMAND ----------

import os
import sys

try:
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # run as a script
except NameError:
    ROOT = os.path.dirname(os.getcwd())                                   # Databricks: cwd = notebooks/
os.environ["GNN_FWA_ROOT"] = ROOT
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
print("project root:", ROOT)

# COMMAND ----------

# B1: synthetic data (skip on real data)
from src.generate import make_data
from src.checks import check_b1_data
make_data.main()
assert check_b1_data.run(), "B1 checks failed"

# COMMAND ----------

# B2: clean -> processed tables -> graph (check_b2 rebuilds both and runs the graph checks)
from src.checks import check_b2
assert check_b2.run(), "B2 checks failed"

# COMMAND ----------

# B3: insights (tables, featured cards, stories) + planted-scenario validation (synthetic only)
from src.insights import run as insights_run
from src.checks import validate_planted
insights_run.main()
assert validate_planted.run(), "B3 validation failed"

# COMMAND ----------

# B4: single offline HTML for the meeting
from src.export import build_static_html
build_static_html.main()

# COMMAND ----------

# Final: manager PDF report (built only after everything above has passed its checks)
from src.export import build_pdf
build_pdf.main()
