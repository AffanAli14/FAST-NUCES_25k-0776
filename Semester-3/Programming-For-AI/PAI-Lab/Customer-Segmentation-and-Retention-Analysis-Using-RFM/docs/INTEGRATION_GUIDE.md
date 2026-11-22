# Integration Guide

How the branches were combined, how modules plug into the application, and the checklist to run after any change.
Architecture: [ARCHITECTURE.md](ARCHITECTURE.md) · Status: [PROGRESS.md](PROGRESS.md).

## 1. How the branches were merged

Each member worked on a separate branch. Affan merged them into `main` with pull requests:

| PR | Branch | Contents |
|---|---|---|
| #3 | `feature/affan-data-ingestion` | generator, `data_ingestion.py`, `data_validation.py`, notebooks 01–02, README, requirements |
| #2 | `feature/affan-nlp` | notebook 05 (product text analysis), `.gitignore` rules |
| #4 | `rfm` | RFM engine, settings, CLI, API, tests, docs, notebook 03 |
| #5 | `feature/rafay-clustering-reporting` | clustering, reporting, their tests, RESULTS.md |

Merged `main`: `f78a917`. Final testing then found the gaps listed in [PROGRESS.md](PROGRESS.md) (F1–F10); they are fixed on `final-testing-fixes`, to be merged with one more pull request.

**For any further change:** branch from `main`, run the checklist in §3, open a pull request. Do not commit to `main` directly.

## 2. How a module plugs into the menu

Each optional module lives at a fixed path and exposes one module-level function. The menu finds it automatically.

| Menu | Module | Owner |
|---|---|---|
| 7 | `src.clustering` | Rafay |
| 8 | `src.text_profiler` | Affan |
| 9 | `src.reporting` | Rafay |
| 10 | `src.api` | Osman |

```python
def run_from_cli(context):
    rfm = context.customer_rfm           # 1 row per customer, columns in RFM_SPEC §5
    data = context.data                  # raw tables: customers, orders, order_items, products
    loader = context.loader              # DataLoader: cleaned customers, joined transactions
    orders = context.rfm_orders          # delivered orders (order_id, customer_id, order_datetime, net_product_revenue)
    settings = context.settings          # dict; settings["paths"][...] are absolute Paths
    out_dir = settings["paths"]["rfm_output"].parent / "clustering"   # e.g. outputs/clustering
    ...
    context.output("text for the user")  # print via the CLI
```

- If the module is missing, its menu entry shows "(not available yet)" instead of failing.
- `tests/test_module_contracts.py` checks that every module listed has `run_from_cli(context)`.
- Results that other options reuse are cached on the context (`clustering_result`, `text_profile_result`); the CLI clears them when data is reloaded or RFM re-runs.

## 3. Test checklist

Run from the project root:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q                 # all tests (~1 minute)
.\.venv\Scripts\python.exe main.py --batch              # needs data/raw (generate once)
.\.venv\Scripts\python.exe main.py                      # try options 1-10
```

- [ ] `pytest`: all green, nothing skipped (210 tests on `final-testing-fixes`)
- [ ] Integration regression still gives the documented segment counts (364/144/246/185/495/266/100) and K-Means k=4. If the data cleaning changes on purpose, update `EXPECTED_SEGMENTS`, RFM_SPEC §4 and RESULTS.md together
- [ ] Menu options 1–9 run on the real data without errors; option 9 writes 7 charts
- [ ] Option 10 / `python -m src.api`: `http://127.0.0.1:5000/summary` answers
- [ ] All notebooks run top to bottom (from `notebooks/` and from the project root); **outputs cleared before commit**
- [ ] `git status` shows no files from `data/`, `outputs/`, `.venv/`; no customer IDs in committed notebooks
- [ ] Offline: no code in `src/` calls the internet (the API only listens on `127.0.0.1`)

## 4. Verified on `final-testing-fixes` (2026-11-22)

| Check | Result |
|---|---|
| Test suite | 210 passed, 0 skipped |
| Notebooks 01–05 | all run, from `notebooks/` and from the project root |
| Menu options 1–10, `--batch`, `python -m src.rfm_analysis / clustering / text_profiler / reporting / api` | all work on the real dataset |
| API endpoints over a real local connection | correct responses and error codes |
| Generator change (`day_of_week`) | generated files byte-for-byte identical |
| Committed notebooks | no outputs, no customer IDs |
