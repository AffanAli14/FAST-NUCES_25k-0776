# CONTRIBUTING.md — Rules for contributors

Read this before changing anything in this project.

Project: **Customer Segmentation and Retention Analysis Using RFM** (AL-2001 PAI Lab, Fall 2026).
Project root (all paths below are relative to it):
`Semester-3/Programming-For-AI/PAI-Lab/Customer-Segmentation-and-Retention-Analysis-Using-RFM/`

## 1. Where to look first

| Need | File |
|---|---|
| What we are building, who owns what, module interfaces | [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md) |
| Current status / what is next | [docs/PROGRESS.md](docs/PROGRESS.md) |
| Phase 1 (data pipeline) verification and known gaps | [docs/PHASE1_REVIEW.md](docs/PHASE1_REVIEW.md) |
| RFM metric, scoring and segment rules | [docs/RFM_SPEC.md](docs/RFM_SPEC.md) |
| Folders, modules, data flow, contracts, tests | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Every raw column, known data issues, planted patterns | [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) |
| Clustering comparison and report results | [docs/RESULTS.md](docs/RESULTS.md) |
| Merging branches, plugging in modules, final test checklist | [docs/INTEGRATION_GUIDE.md](docs/INTEGRATION_GUIDE.md) |
| Original proposal (source of truth for scope) | `docs/PAI_project-documentation.docx` |
| Setup + dataset generation | [README.md](README.md) |

## 2. Branches and ownership

| Branch | Owner | Rule |
|---|---|---|
| `main` | team | Do not commit, merge or push to it from a feature branch session. |
| `feature/affan-data-ingestion` | Affan Ali | Phase 1. Do not commit to it unless you are Affan. |
| `rfm` | Muhammad Osman Abbasi | RFM, CLI, local API, integration tests. Branched from Affan's tip `eb18928`. Push only `rfm`. |
| `feature/rafay-clustering-reporting` | Abdur Rafay Ahmed | Clustering, charts, report. Branched from `rfm`. |

**Protected files** — do not modify, overwrite or delete unless you own them:
`scripts/make_rich_dataset.py`, `src/data_ingestion.py`, `src/data_validation.py`, `README.md`, `notebooks/01_*`, `notebooks/02_*` (Affan).
If a protected file needs a change, write it up in [docs/PROGRESS.md](docs/PROGRESS.md) under "Requests to other owners" instead.

## 3. Hard rules

1. **Never commit data.** `data/raw/`, `data/processed/`, generated CSVs, `.venv/` and model files stay local. The dataset is restricted to academic use.
2. **Do not re-run the generator if its outputs exist** — it raises `FileExistsError` by design. It writes to paths relative to the current directory, so run it from the project root.
3. **Run everything from the project root** so `from src.x import y` works (there is no installed package).
4. **Python 3.12** with pinned versions from `requirements.txt` (pandas 3.x — string columns are `StringDtype`, not `object`).
5. **Reuse Phase 1, don't duplicate it.** RFM input comes from `src.data_validation.prepare_rfm_orders(orders, customers)`. Do not re-implement cleaning.
6. **Business rules are fixed** (from the proposal): snapshot `2026-10-01`; Delivered orders only; frequency = distinct order IDs; monetary = `subtotal - discount_amount` (shipping excluded); customers with no qualifying order get a separate label.
7. Fixed random seeds (`random_state=42` unless a module documents otherwise) for anything stochastic.
8. Update [docs/PROGRESS.md](docs/PROGRESS.md) when you finish a task.

## 4. Commands

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\make_rich_dataset.py          # once
.\.venv\Scripts\python.exe -m src.rfm_analysis                    # RFM -> outputs/rfm/
.\.venv\Scripts\python.exe main.py                                 # interactive menu (--batch for non-interactive)
.\.venv\Scripts\python.exe -m pytest -q                            # unit tests, no real data needed
```

**Drive E only (team member's machine rule):** install nothing outside the project. The venv's `pip.ini` disables the pip cache; pytest temp files go to `.pytest_tmp/` (see `pytest.ini`). When running Jupyter headless, set `JUPYTER_RUNTIME_DIR`, `JUPYTER_DATA_DIR`, `JUPYTER_CONFIG_DIR`, `IPYTHONDIR` to folders under `.venv/jupyter/`.

Phase 1 smoke check (expected `(7784, 4)`):

```powershell
.\.venv\Scripts\python.exe -c "from src.data_ingestion import load_project_data; from src.data_validation import prepare_rfm_orders; d = load_project_data('data/raw'); print(prepare_rfm_orders(d['orders'], d['customers']).shape)"
```

## 5. Code conventions

- Functions/classes live in `src/`; notebooks only call into `src/` and show results.
- Commit notebooks **without outputs** (outputs show customer identifiers, which the data terms keep out of the repo).
- Tests use small hand-built fixtures in `tests/conftest.py`, never the real dataset.
- One module per owner area (see PROJECT_PLAN §4). New files are preferred over editing someone else's.
- Raise `ValueError` / `FileNotFoundError` with a clear message on bad input; never silently drop rows without counting them.
- Outputs go under `outputs/<area>/` (e.g. `outputs/rfm/`).
- Keep commits small and descriptive; one logical change per commit.
