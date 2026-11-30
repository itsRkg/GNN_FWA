# GNN_FWA — Graph analytics and GNNs for Fraud, Waste & Abuse in health insurance

**Goal:** connect policy, sourcing-hierarchy and claim data into one graph. Use it first for visual stories and label-free red flags, then grow it into GNN-based FWA scoring on the same graph.

**Current stage:** B1–B4 and the manager PDF are done; next is B6 (rehearsal), B5 (Streamlit) optional. See `progress_tracker.md`.

**Start every session with `00_BIBLE.md`**, then `handover.md` (top entry), then `progress_tracker.md`.

## Folder map

| Path | What's in it |
|---|---|
| `00_BIBLE.md` | **Read first.** Working rules, environment, decision log, assumptions, file map, conventions |
| `handover.md` | Session-by-session log: what was done, open questions, next steps |
| `session_plan.md` | Build blocks B1–B6: tasks, outputs, "Done when" checks |
| `progress_tracker.md` | Status of each block, task checklist, open questions |
| `plan.md` | Research plan and literature review for label-free GNN FWA detection (20 Nov 2026) |
| `docs/01_scope_and_demo.md` | Scope (in/out/later), demo storyline, planted scenarios, build plan, roadmap, asks, open questions |
| `docs/02_graph_design.md` | Entities vs events vs attributes, rules for node/property/edge, placement of every current field, schema v0, how the graph grows and what each change costs |
| `docs/03_insights_catalog.md` | Insight maturity ladder (L0–L4), metric definitions, insights per lens, graph algorithms, how scope grows with new data |
| `docs/04_modelling_path.md` | Rules → peer stats → graph algorithms → unsupervised → GNN → weak/PU supervision; candidate model tasks |
| `docs/05_literature_and_industry.md` | How insurers built graph solutions (Zurich, Neo4j, medical KG, Indian context), IRDAI 2025 fraud framework, ROHINI, schema-growth literature |
| `config/graph_schema_v0.yaml` | Draft machine-readable schema: every source column mapped to a node, edge or property, with an `available_at` tag |
| `config/settings.yaml`, `config/synthetic.yaml` | Paths + seed; every synthetic size, rate, ICD code and planted-scenario parameter |
| `data/synthetic/`, `data/reference/` | Generated tables (synthetic, real column names) and the ICD master |
| `src/generate/` | B1 generator (`make_data.py` is the entry point) |
| `outputs/` | Reports and build outputs (`b1_sanity.txt`, later graph, tables, HTML) |

## How to run (from this folder)

```
pip install -r requirements.txt
python -m src.generate.make_data       # B1: writes data/synthetic/*.csv, data/reference/icd_master.csv, outputs/b1_sanity.txt (~10 s)
python -m src.checks.check_b1_data     # B1: 29 integrity checks
python -m src.checks.check_b2          # B2: clean -> data/processed, build outputs/graph.pkl, 16 checks
python -m src.insights.run             # B3: outputs/tables, insights.json, b3_stories.md
python -m src.checks.validate_planted  # B3: 6 checks (planted stories found without the truth file)
python -m src.export.build_static_html # B4: outputs/demo_static.html (offline)
python -m src.export.build_pdf         # outputs/GNN_FWA_demo_report.pdf

python notebooks/run_all.py            # or: everything above in one go (~20-30 s)
```

## Code layout

See `00_BIBLE.md` §7 (folders `src/generate`, `src/clean`, `src/graph`, `src/insights`, `src/export`, `src/checks`, `app/`, `notebooks/`, `outputs/`).
