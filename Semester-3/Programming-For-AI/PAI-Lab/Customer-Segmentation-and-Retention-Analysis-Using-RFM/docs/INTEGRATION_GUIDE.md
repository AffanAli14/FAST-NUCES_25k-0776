# Integration Guide

For whoever combines the branches and runs final testing (planned: **Abdul Rafay**).
Written 2026-11-15 when Osman's `rfm` branch was complete. Architecture: [ARCHITECTURE.md](ARCHITECTURE.md) · Status: [PROGRESS.md](PROGRESS.md).

## 1. Branch state at hand-off

| Branch | Tip | Contains | On `main`? |
|---|---|---|---|
| `main` | `e4fb81d` | project skeleton + unrelated COAL-Lab Pacman PR | — |
| `feature/affan-data-ingestion` | `eb18928` | Phase 1: generator, `data_ingestion.py`, `data_validation.py`, notebooks 01–02, README, requirements | **no** |
| `rfm` | see `git log rfm` | **all of Affan's branch** (it starts at `eb18928`) + RFM engine, settings, CLI, API, tests, docs | no |
| Rafay's branch | — | clustering, reporting | not created yet |

Checked with `git merge-tree` (dry run): `rfm → main` and `feature/affan-data-ingestion → main` both merge **without conflicts**; `main` only changed files outside this project since the branches split (`6cd1444`).

Because `rfm` contains Affan's commits, a PR from `rfm` to `main` will also list them. Merge Affan's branch first if you want each PR to show only its owner's work.

## 2. Recommended merge order

```
1. feature/affan-data-ingestion → main     (Phase 1)
2. rfm                          → main     (RFM, CLI, API; now only Osman's commits in the diff)
3. Rafay's branch               → main     (start it from main after step 2, or merge main into it)
4. Affan's NLP branch           → main
5. Final integration commit on main: README update, run full tests, demo
```

Commands (one possible way, using GitHub PRs or locally):

```powershell
git fetch origin
git switch main; git pull
git merge --no-ff origin/feature/affan-data-ingestion
git merge --no-ff origin/rfm
# then for each teammate branch: git merge --no-ff origin/<branch>
```

Only `main`'s owner/leader should merge into `main`; agree this in the team first (open decision D3 in PROGRESS).

## 3. Files several people may touch (likely conflict spots)

| File | Who | How to resolve |
|---|---|---|
| `requirements.txt` | `rfm` added `flask==3.1.3`, `pytest==9.2.0` | keep every pinned line from all branches |
| `.gitignore` | `rfm` filled it (was empty) | keep `rfm`'s version and add new lines |
| `config/settings.json` | `rfm` created it | teammates **add** their own sections (e.g. `"clustering": {"k_range": [2, 8]}`); don't change the existing keys |
| `src/cli.py` `OPTIONAL_STEPS` | `rfm` | only edit if a module name differs from the plan |
| `docs/PROGRESS.md` | everyone | keep all rows; newest log entries on top |
| `README.md` | Affan | see §7 for suggested additions |

## 4. How each module plugs in

1. Put the module at the agreed path: `src/clustering.py`, `src/text_profiler.py`, `src/reporting.py`.
2. Add a module-level function:

```python
def run_from_cli(context):
    rfm = context.customer_rfm           # 1 row per customer, columns in RFM_SPEC §5
    data = context.data                  # {"customers", "orders", "order_items", "products"}
    orders = context.rfm_orders          # delivered orders (order_id, customer_id, order_datetime, net_product_revenue)
    settings = context.settings          # dict; settings["paths"][...] are absolute Paths
    out_dir = settings["paths"]["rfm_output"].parent / "clustering"   # e.g. outputs/clustering
    ...
    context.output("Silhouette K-Means: 0.41 ...")   # print via the CLI
```

3. The menu entry stops saying "(not available yet)" automatically. `tests/test_module_contracts.py` starts checking the hook automatically (it is skipped while the module is missing).

Inputs ready for each module (verified by `tests/test_integration.py`):

| Module | Input | Notes |
|---|---|---|
| Clustering | `customer_rfm` rows with `frequency > 0` (1,700) → `np.log1p(recency_days, frequency, monetary)` → `StandardScaler` | use `settings["random_state"]` (42) |
| Text profiler | `order_items` ⨝ `products` ⨝ `rfm_orders` ⨝ `customer_rfm[["customer_id","segment"]]` | 6 purchasing segments; 38 product names only (sparse) |
| Reporting | `analyzer.summary()` / `segment_summary.csv`, plus clustering + NLP outputs | revenue from orders, not the flat file |

## 5. Integration test checklist

Run from the project root after every merge:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q                 # all tests, ~10 s
.\.venv\Scripts\python.exe main.py --batch              # needs data/raw (generate once)
.\.venv\Scripts\python.exe main.py                      # try options 7-10
```

- [ ] `pytest` all green; `test_module_contracts.py` no longer skips merged modules
- [ ] `test_integration.py` regression still gives the documented segment counts (364/144/246/185/495/266/100). If Phase 1 cleaning changes, these counts may change on purpose → update `EXPECTED_SEGMENTS` and RFM_SPEC §4 together
- [ ] Menu options 7, 8, 9 run on the real data without errors
- [ ] Option 10 / `python -m src.api`: `http://127.0.0.1:5000/summary` answers
- [ ] Notebooks run top to bottom; **outputs cleared before commit**
- [ ] `git status` shows no files from `data/`, `outputs/`, `.venv/`
- [ ] Offline check: everything above works with the network disconnected (proposal requirement)

## 6. Open items that affect integration

From [PHASE1_REVIEW.md](PHASE1_REVIEW.md) and [PROGRESS.md](PROGRESS.md):

| # | Item | Owner | Impact if not done |
|---|---|---|---|
| G2/G3 | customer cleaning (missing gender/age, city case) only in notebook 02 | Affan | demographic charts wrong/duplicated cities |
| G4/G6 | `DataLoader` class + data-quality tests (proposal §3.1, §7) | Affan | OOP and testing marks |
| G9 | proposal/README order count (8,786) and repo URL | Affan | doc accuracy |
| G12 | notebooks 01–02 committed with outputs showing customer IDs/names | Affan | data terms (proposal §5) |
| D3 | who merges into `main` and when | team | — |
| D4 | confirm `run_from_cli(context)` hook + module names | Rafay, Affan | menu options 7–9 |
| — | proposal §3.1 `BaseSegmenter` → `KMeansSegmenter` / `AgglomerativeSegmenter` (inheritance + polymorphism) | Rafay | OOP marks |
| — | evaluation tests and results docs (proposal §7) | Rafay | testing marks |

## 7. Suggested README additions (for the README owner after merging)

```markdown
### 6. Run the analysis
.\.venv\Scripts\python.exe main.py            # interactive menu
.\.venv\Scripts\python.exe main.py --batch    # load -> RFM -> export (outputs/rfm/)

### 7. Local results API (read-only)
.\.venv\Scripts\python.exe -m src.api         # http://127.0.0.1:5000/summary

### 8. Tests
.\.venv\Scripts\python.exe -m pytest -q

Also: change the clone command from `--branch feature/affan-data-ingestion` to `main`,
and link docs/ARCHITECTURE.md, docs/DATA_DICTIONARY.md, docs/RFM_SPEC.md.
```
