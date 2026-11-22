# Architecture

How the project is put together: folders, modules, data flow, contracts between owners, configuration, error handling and tests.
Scope and ownership: [PROJECT_PLAN.md](PROJECT_PLAN.md) · Column meanings: [DATA_DICTIONARY.md](DATA_DICTIONARY.md) · Merging branches: [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md).

Status legend: ✅ on `rfm` · 🅰 on Affan's branch (also contained in `rfm`) · 🅡 on `feature/rafay-clustering-reporting` (built on `rfm`) · ⏳ planned, owner's branch.

## 1. Folder structure

```
Customer-Segmentation-and-Retention-Analysis-Using-RFM/      <- project root; run everything from here
├── main.py                       ✅ entry point: menu CLI, --batch, --settings
├── config/settings.json          ✅ snapshot date, paths, score bands, seed, API host/port
├── scripts/make_rich_dataset.py  🅰 synthetic dataset generator (seed 7, run once)
├── src/
│   ├── data_ingestion.py         🅰 load_project_data()
│   ├── data_validation.py        🅰 clean_order_headers(), validate_order_headers(), prepare_rfm_orders()
│   ├── config.py                 ✅ load_settings(), PROJECT_ROOT
│   ├── rfm_analysis.py           ✅ RFMAnalyzer, label_segments(), build_rfm()
│   ├── cli.py                    ✅ RFMCli, PipelineContext, run_batch(), main()
│   ├── api.py                    ✅ create_app(), ResultsStore, serve(), run_from_cli()
│   ├── clustering.py             🅡 BaseSegmenter → KMeansSegmenter, AgglomerativeSegmenter; run_clustering()
│   ├── text_profiler.py          ⏳ Affan — TextProfiler
│   └── reporting.py              🅡 ReportBuilder: plot(), export_csv(), write_summary()
├── notebooks/
│   ├── 01_data_exploration.ipynb 🅰
│   ├── 02_data_quality.ipynb     🅰
│   └── 03_rfm_analysis.ipynb     ✅
├── tests/                        ✅ pytest (see §8)
├── docs/                         ✅ this documentation + proposal .docx
├── data/        (git-ignored)    raw/*.csv, processed/hearth_co_sales_flat.csv
├── outputs/     (git-ignored)    rfm/, clustering/, report/ (later nlp/)
├── requirements.txt              pinned: numpy, pandas, matplotlib, scikit-learn, seaborn, jupyter, ipykernel, requests, flask, pytest
├── pytest.ini                    ✅ test paths, temp dir inside project, `integration` marker
├── CONTRIBUTING.md               ✅ rules for contributors
└── README.md                     🅰 setup guide
```

`src/` is a plain folder (no `__init__.py`, no install): imports work because commands run from the project root (`pytest.ini` sets `pythonpath = .` for tests).

## 2. Layers and data flow

```
                    config/settings.json ──► src/config.load_settings()
                                                   │ (paths resolved to absolute)
                                                   ▼
 data/raw/*.csv ──► load_project_data() ──► prepare_rfm_orders() ──► RFMAnalyzer.run() ──► export()
   (4 tables)        🅰 dict of DataFrames    🅰 7,784 delivered        ✅ 1,800 customers     ✅ outputs/rfm/*.csv
                                               orders × 4 cols           scores + segment           │
                                                                              │                     │
                        ┌─────────────────────────────────────────────────────┤                     │
                        ▼                         ▼                           ▼                     ▼
              🅡 clustering (Rafay)     ⏳ text_profiler (Affan)     🅡 reporting (Rafay)     ✅ api.py (read-only)
              log1p+scale R/F/M          TF-IDF of product names     charts, CSV, TXT         serves the CSVs
                        └──────────── all reachable from the menu in cli.py ───────────────────────┘
```

**Interfaces (CLI / API) never compute business logic themselves**; they call `src/` modules. The API only reads exported CSVs, so it can be started without reloading raw data.

## 3. Modules on this branch (public API)

### `src/config.py`
| Name | Purpose |
|---|---|
| `PROJECT_ROOT` | absolute path of the project root |
| `load_settings(path=None) -> dict` | reads `config/settings.json` (or `path`), checks required keys/types and the snapshot date, resolves `paths.*` to absolute `Path`s. Raises `FileNotFoundError` / `ValueError`. |

### `src/rfm_analysis.py`
| Name | Purpose |
|---|---|
| `RFMAnalyzer(snapshot_date, frequency_bins, score_groups)` | the RFM engine; validates bins on construction |
| `.from_settings(settings)` | build from `load_settings()` output |
| `.calculate(rfm_orders, customers)` | R/F/M for every customer (non-buyers kept) |
| `.score()` | 1–5 scores, `rfm_code`, `rfm_total` |
| `.assign_segments()` | one segment per customer |
| `.run(rfm_orders, customers)` | the three steps in order; returns the customer table |
| `.summary()` | per-segment table (all 7 segments, fixed order) |
| `.get_customer(id)` | one row as dict; `KeyError` if unknown |
| `.export(dir)` | writes `customer_rfm.csv`, `segment_summary.csv`; returns paths |
| `.customer_metrics` | property: copy of the current table |
| `label_segments(scored_df)` | applies the segment rules to any table with `r/f/m_score` |
| `SEGMENT_RULES`, `SEGMENT_ORDER`, `SEGMENT_ACTIONS`, `NO_PURCHASE`, `OUTPUT_COLUMNS` | rule table and constants |
| `build_rfm(settings=None)` | raw CSVs → Phase 1 → RFM → export (used by `python -m src.rfm_analysis`) |

Steps must run in order; calling one early raises `RuntimeError`. Inputs are never modified.

### `src/cli.py`
| Name | Purpose |
|---|---|
| `PipelineContext` | shared state: `settings`, `data`, `rfm_orders`, `analyzer`, `output`; property `customer_rfm` |
| `RFMCli(settings, input_func, output)` | the menu; I/O injectable for tests |
| `OPTIONAL_STEPS` | menu slots 7–10 → module name, label, owner |
| `module_available(name)` | import check without importing |
| `run_batch(settings)` | load → RFM → export → summary, no prompts |
| `main(argv)` | argument parsing; returns exit code 0/1 |

Menu: 1 load+validate · 2 RFM · 3 summary + suggested actions · 4 customer lookup · 5 segment listing (top 10 by spend) · 6 export · 7 clustering · 8 text profiles · 9 report · 10 API · 0 exit. Options 3–6 run missing prerequisites automatically.

### `src/api.py`
| Endpoint (GET) | Returns |
|---|---|
| `/health` | `{"status": "ok", "results_available": bool}` |
| `/summary` | totals + per-segment table |
| `/segments` | name, size, %, suggested action, URL slug |
| `/segments/<name or slug>/customers?limit=50&offset=0` | members, highest monetary first; `limit` 1–500 |
| `/customers/<id>` | one customer (case-insensitive ID) |

Errors are JSON `{"error", "status"}`: 400 bad query, 404 unknown segment/customer/route, 405 non-GET, 503 results not exported yet. Binds to `127.0.0.1` (settings `api.host/port`). If Flask is not installed, `create_app` raises `RuntimeError` pointing to the CLI (the "CLI fallback").

## 4. Data contracts between owners

| Producer → consumer | Contract | Defined in |
|---|---|---|
| raw CSVs → everyone | 4 tables, columns and known issues | [DATA_DICTIONARY.md](DATA_DICTIONARY.md) |
| Phase 1 → RFM | `prepare_rfm_orders()` → `order_id, customer_id, order_datetime, net_product_revenue` (Delivered only) | [PHASE1_REVIEW.md](PHASE1_REVIEW.md) |
| RFM → clustering, NLP, reporting, API | `outputs/rfm/customer_rfm.csv` (1 row/customer) + `segment_summary.csv` | [RFM_SPEC.md §5](RFM_SPEC.md) |
| CLI → plug-in modules | `run_from_cli(context)` with `PipelineContext` | [PROJECT_PLAN.md §5.1](PROJECT_PLAN.md) |
| Clustering input | `log1p` of `recency_days, frequency, monetary` for the 1,700 buyers, then `StandardScaler` | integration test `test_clustering_input_is_ready` |
| NLP input | `order_items` ⨝ `products` ⨝ delivered orders ⨝ `customer_rfm.segment` | integration test `test_nlp_input_join_is_complete` |

Suggested output folders for teammates: `outputs/clustering/`, `outputs/nlp/`, `outputs/report/` (all git-ignored).

## 5. Configuration (`config/settings.json`)

| Key | Value | Used by |
|---|---|---|
| `snapshot_date` | `"2026-10-01"` | Phase 1 cut-off, RFM recency |
| `random_state` | `42` | clustering / any randomness (teammates) |
| `paths.raw_data` | `data/raw` | loader |
| `paths.rfm_output` | `outputs/rfm` | export, API |
| `rfm.score_groups` | `5` | quintiles |
| `rfm.frequency_bins` | `[1, 2, 3, 5, 9]` | F score lower bounds |
| `api.host`, `api.port` | `127.0.0.1`, `5000` | API |

Teammates may add their own sections (e.g. `"clustering": {...}`); `load_settings` only validates the keys above and passes the rest through.

## 6. Error handling

- Bad files / settings / input data → `FileNotFoundError` or `ValueError` with a specific message (raised in `src/`).
- Calling RFM steps out of order → `RuntimeError`.
- CLI catches these (`USER_ERRORS`), prints `Error: …` and keeps the menu running; `main()` returns exit code 1.
- API turns errors into JSON with an HTTP status; never a stack trace.

## 7. Design decisions

| Decision | Why |
|---|---|
| RFM on order headers (`subtotal − discount_amount`), not the flat file | flat-file per-line rounding differs by ≤ 0.02 per order; headers match the README rules |
| F uses fixed bands, R/M use rank quintiles | 45% of buyers have F = 1, so F quintiles are impossible; ranks make R/M groups exactly equal |
| Ties broken by `customer_id` | deterministic output, byte-identical across runs |
| Ordered rule table for segments | mutually exclusive segments, easy to read and test (125 score combinations tested) |
| API reads exported CSVs | read-only by design, fast start, same numbers as the CLI export |
| Optional modules via `run_from_cli(context)` | each owner works on their own branch; integration needs no edits to `cli.py` |
| Notebooks committed without outputs | data terms keep customer identifiers out of the repo |

## 8. Tests (`pytest`)

| File | What | Data |
|---|---|---|
| `tests/conftest.py` | fixtures: hand-checked orders; tiny raw-data project + settings | built in code |
| `test_rfm_analysis.py` | metrics, validation, bands, quintiles, ties, every segment rule, summary/export | fixtures |
| `test_config.py` | settings loading and every error path | fixtures |
| `test_cli.py` | menu flows via scripted input, errors, plug-in hook, batch mode | tiny project |
| `test_api.py` | all endpoints, pagination, errors, read-only, Flask-missing fallback, menu option 10 | tiny project |
| `test_integration.py` (`-m integration`) | real generator → Phase 1 → RFM → CLI → API; regression of segment counts; clustering/NLP hand-off | generated in temp dir |
| `test_module_contracts.py` | each plugged module has `run_from_cli(context)`; skips until modules exist | — |

```powershell
.\.venv\Scripts\python.exe -m pytest -q                       # everything (~10 s)
.\.venv\Scripts\python.exe -m pytest -q -m "not integration"  # fast unit tests only
```

## 9. Lab coverage (proposal §6) — where it is implemented

| Lab | Concept | Where (this branch) |
|---|---|---|
| 01–03 | control flow, data structures | `cli.py` menu loop, dict dispatch, rule tables |
| 04 | functions, lambda, map/filter | `SEGMENT_RULES` lambdas, `label_segments`, `_rank_to_score` |
| 05 | classes, encapsulation, polymorphism | `RFMAnalyzer` (private state, read-only property), `RFMCli`, `PipelineContext`, `ResultsStore`; polymorphic plug-ins via `run_from_cli`; 🅡 abstract `BaseSegmenter` with two subclasses |
| 06 | files, JSON, exceptions, web API | CSV in/out, `settings.json`, custom error paths, Flask API |
| 07 | NumPy vectorisation | `np.searchsorted` F bands, `np.ceil` quintiles, `np.select` segments |
| 08 | Pandas | groupby/merge/reindex in RFM and summary |
| 09 | Matplotlib/Seaborn | 🅡 `reporting.py`: 6 charts |
| 10–11 | ML model comparison | 🅡 `clustering.py`: K-Means vs Ward, silhouette + stability — [RESULTS.md](RESULTS.md) |
| 12 | NLP (TF-IDF) | Affan (text profiler) |
| 14 | documentation, modularity, tests, ethics | `docs/`, 110+ tests, seeds, data kept out of Git |
