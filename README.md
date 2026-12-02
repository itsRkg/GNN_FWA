# GNN_FWA — graphs and GNNs for Fraud, Waste & Abuse in health insurance

**Goal now:** a supervised claim-level FWA classifier with reasons, on real data in Databricks, that beats the current claims model; hospital/agent identification and soft signals on top. A synthetic-data demo (graph, 360 views, review signals, HTML + PDF) is done and its code is reused.

**Start every session with `00_BIBLE.md`**, then the top entry of `handover.md`, then `sessions/session_plan.md` and "Next" in `progress_tracker.md`.

## Folder map

| Path | What's in it |
|---|---|
| `00_BIBLE.md` | Rules, current goal, decisions, assumptions, file map |
| `handover.md` | Last 3 sessions: what was done, next step |
| `progress_tracker.md` | Status of every block, all open questions |
| `sessions/session_plan.md` | Step-by-step session roadmap, gates (no model before S10), next step |
| `sessions/decision_log.md` | In-session log: concerns, ideas, teaching notes, decisions |
| `docs/07_model_build_blueprint.md` | Model build: signals, M2/M3/M4, batching, blocks R0–R6 |
| `docs/06_tech_requirements.md` | Stack, compliance, cluster_1 install, versions, licences, fallbacks |
| `docs/02_graph_design.md`, `docs/03_insights_catalog.md` | Field placement in the graph; metric definitions and 360 panels |
| `requirements/` | cluster_1 install list (route C), lock, observed-version constraints, licences |
| `notebooks/` | `00a_cluster_diagnose.py`, `00_env_check.py` (cluster), `run_all.py` (synthetic pipeline) |
| `config/`, `src/` | Settings, schema YAML, synthetic generator, cleaning, graph, insights, HTML/PDF export, checks |
| `archive/` | History and superseded docs (not needed for normal work) |

## Run the synthetic pipeline (laptop)

```
pip install -r requirements.txt
python notebooks/run_all.py      # generate -> clean -> graph -> insights -> HTML + PDF, with all checks (~20-30 s)
```

Single steps: `python -m src.generate.make_data`, `src.checks.check_b1_data`, `src.checks.check_b2`, `src.insights.run`, `src.checks.validate_planted`, `src.export.build_static_html`, `src.export.build_pdf`.

## Set up cluster_1

See `docs/06_tech_requirements.md` §5.3 (remove the CUDA torch, wheels in the volume, GraphFrames JAR, `%pip install -r requirements/requirements-gnnfwa-cluster1-C.txt -c requirements/cluster1-observed-constraints.txt`, then the two check notebooks).
