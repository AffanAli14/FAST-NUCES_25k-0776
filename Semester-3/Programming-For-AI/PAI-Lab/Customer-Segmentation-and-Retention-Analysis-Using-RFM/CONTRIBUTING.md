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
| Clustering, report and NLP results | [docs/RESULTS.md](docs/RESULTS.md) |
| How the branches were merged, plugging in modules, test checklist | [docs/INTEGRATION_GUIDE.md](docs/INTEGRATION_GUIDE.md) |
| Original proposal (source of truth for scope) | `docs/PAI_project-documentation.docx` |
| Setup + dataset generation | [README.md](README.md) |

## 2. Branches and ownership

All feature branches are merged into `main`, which is the source of truth.

| Branch | Owner | Status |
|---|---|---|
| `main` | team | Integrated project. Change it only through pull requests. |
| `feature/affan-data-ingestion`, `feature/affan-nlp` | Affan Ali | Merged (PRs #3, #2). |
| `rfm` | Muhammad Osman Abbasi | Merged (PR #4). |
| `feature/rafay-clustering-reporting` | Abdur Rafay Ahmed | Merged (PR #5). |
| `final-testing-fixes` | Muhammad Osman Abbasi | Final testing and fixes; to be merged by pull request. |

**Workflow:** create a branch from `main`, commit there, open a pull request. Do not commit to `main` directly.

**Module owners** (ask the owner before changing their module): data pipeline, cleaning, `DataLoader`, NLP and notebooks 01, 02, 05 — Affan; RFM, CLI, API, notebook 03 — Osman; clustering, reporting, notebook 04 — Rafay.

## 3. Hard rules

1. **Never commit data.** `data/raw/`, `data/processed/`, generated CSVs, `.venv/` and model files stay local. The dataset is restricted to academic use.
2. **Do not re-run the generator if its outputs exist** — it raises `FileExistsError` by design. It writes to paths relative to the current directory, so run it from the project root.
3. **Run everything from the project root** so `from src.x import y` works (there is no installed package).
4. **Python 3.12** with pinned versions from `requirements.txt` (pandas 3.x — string columns are `StringDtype`, not `object`).
5. **Reuse the data pipeline, don't duplicate it.** Load data with `src.data_loader.DataLoader(...).run()`: it wraps `prepare_rfm_orders` (RFM input) and `clean_customers`, and builds the joined transactions. Do not re-implement cleaning.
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
.\.venv\Scripts\python.exe -m src.api                              # read-only API (after --batch)
.\.venv\Scripts\python.exe -m pytest -q                            # all tests (~1 minute)
.\.venv\Scripts\python.exe -m pytest -q -m "not integration"       # unit tests only, no real data needed
```

**Drive E only (team member's machine rule):** install nothing outside the project. The venv's `pip.ini` disables the pip cache; pytest temp files go to `.pytest_tmp/` (see `pytest.ini`). When running Jupyter headless, set `JUPYTER_RUNTIME_DIR`, `JUPYTER_DATA_DIR`, `JUPYTER_CONFIG_DIR`, `IPYTHONDIR` to folders under `.venv/jupyter/`.

Phase 1 smoke check (expected `(7784, 4)`):

```powershell
.\.venv\Scripts\python.exe -c "from src.data_ingestion import load_project_data; from src.data_validation import prepare_rfm_orders; d = load_project_data('data/raw'); print(prepare_rfm_orders(d['orders'], d['customers']).shape)"
```

## 5. Code conventions

- Functions/classes live in `src/`; notebooks only call into `src/` and show results.
- Commit notebooks **without outputs** (outputs show customer identifiers, which the data terms keep out of the repo).
- Unit tests use small hand-built fixtures (`tests/conftest.py`, `tests/helpers_synthetic.py`); integration tests (`-m integration`) generate the real dataset in a temporary folder.
- One module per area (see PROJECT_PLAN §4). Modules plug into the menu with a `run_from_cli(context)` function.
- Raise `ValueError` / `FileNotFoundError` with a clear message on bad input; never silently drop rows without counting them.
- Outputs go under `outputs/<area>/` (e.g. `outputs/rfm/`).
- Keep commits small and descriptive; one logical change per commit.
