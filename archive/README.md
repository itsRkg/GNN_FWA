# Archive — history and superseded files

Nothing here is needed for normal work; the bible, tracker and `docs/06`/`07` hold everything in force. Files were **moved, not changed** (1 Dec 2026, on the user's request), except `handover_history.md`, which collects the older handover entries.

| File | What it was | Superseded by |
|---|---|---|
| `handover_history.md` | Handover entries up to 1 Dec 2026 16:03 (Sessions 1–8) | `handover.md` (3 newest entries) |
| `plan.md` | Research plan + literature review for **label-free** GNN FWA detection (20 Nov 2026) | `docs/07` (supervised direction); its literature is still useful background |
| `session_plan.md` | Build blocks B1–B6 for the synthetic demo (all done) | `progress_tracker.md` |
| `docs/01_scope_and_demo.md` | Demo scope, storyline, planted scenarios (§4), roadmap (§6), asks (§7). **`src/export/build_pdf.py` reads §6 and §7 from here** | bible §1 |
| `docs/04_modelling_path.md` | Label-free modelling ladder (rules → unsupervised → GNN) | `docs/07` |
| `docs/05_literature_and_industry.md` | Industry graph platforms, IRDAI/ROHINI context, schema-growth papers | `docs/06` §3 + Sources |
| `docs/b6_change_log.md` | The 16 wording/model changes of the demo review (B6) | bible D27 |
| `docs/md_visuliser.ipynb` | Notebook of pasted copies of the docs (for viewing) | the docs themselves |
| `docs/06_tech_requirements_v1.3.md` | Tech requirements v1.3: stock 17.3 LTS ML add-on, routes A/B, Runtime 18 LTS plan for a new cluster | `docs/06` v2.0 |
| `requirements/requirements-gnnfwa-cluster1-A.txt`, `-B.txt` | Tested alternative routes for cluster_1: A = keep ML runtime torch 2.7.0 (pyg_lib 0.5.0+pt27cpu), B = torch 2.9.0+cpu (pyg_lib 0.7.0+pt29cpu) | route C (`docs/06` §5) |
| `requirements/*dbr17.3ml*`, `runtime-dbr17.3lts-ml-constraints.txt` | Add-on set for a **stock** 17.3 LTS ML cluster (tested) | — |
| `requirements/requirements-gnnfwa.txt`, `-lock.txt`, `runtime-dbr18lts-constraints.txt`, `package_licences.csv` | Full pinned set for a **new Runtime 18 LTS** cluster (tested 11/11) | use only if a new cluster is created |
| `requirements/package_licences_dbr17.3ml_additions.csv` | Licences of the 17.3 ML add-on | — |
