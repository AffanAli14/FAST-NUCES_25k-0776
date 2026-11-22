# Architecture

How the project is put together: folders, modules, data flow, contracts between modules, configuration, error handling and tests.
Scope and ownership: [PROJECT_PLAN.md](PROJECT_PLAN.md) · Column meanings: [DATA_DICTIONARY.md](DATA_DICTIONARY.md) · Results: [RESULTS.md](RESULTS.md).

Owners: **A** = Affan Ali · **O** = Muhammad Osman Abbasi · **R** = Abdur Rafay Ahmed.

## 1. Folder structure

```
Customer-Segmentation-and-Retention-Analysis-Using-RFM/      <- project root; run everything from here
├── main.py                       O  entry point: menu CLI, --batch, --settings
├── config/settings.json          O  snapshot date, paths, score bands, clustering options, seed, API host/port
├── scripts/make_rich_dataset.py  A  synthetic dataset generator (seed 7, run once)
├── src/
│   ├── data_ingestion.py         A  load_project_data()
│   ├── data_validation.py        A  clean_order_headers(), validate_order_headers(), prepare_rfm_orders()
│   ├── customer_cleaning.py      A  clean_customers(), normalise_city(), cleaning_report()
│   ├── data_loader.py            A  DataLoader: load(), validate(), clean(), join(), run()
│   ├── config.py                 O  load_settings(), PROJECT_ROOT
│   ├── rfm_analysis.py           O  RFMAnalyzer, label_segments(), build_rfm()
│   ├── clustering.py             R  BaseSegmenter → KMeansSegmenter, AgglomerativeSegmenter; run_clustering()
│   ├── text_profiler.py          A  TextProfiler; profile_segments(), profile_groups(), category_mix()
│   ├── reporting.py              R  ReportBuilder: plot(), export_csv(), write_summary(), build()
│   ├── cli.py                    O  RFMCli, PipelineContext, run_batch(), main()
│   └── api.py                    O  create_app(), ResultsStore, serve(), run_from_cli()
├── notebooks/
│   ├── 01_data_exploration.ipynb A
│   ├── 02_data_quality.ipynb     A
│   ├── 03_rfm_analysis.ipynb     O
│   ├── 04_clustering_and_report.ipynb  R
│   └── 05_product_text_analysis.ipynb  A
├── tests/                        all  pytest (see §8)
├── docs/                         all  documentation + proposal .docx
├── data/        (git-ignored)    raw/*.csv, processed/hearth_co_sales_flat.csv
├── outputs/     (git-ignored)    rfm/, clustering/, nlp/, report/
├── requirements.txt              pinned: numpy, pandas, matplotlib, scikit-learn, seaborn, jupyter, ipykernel, requests, flask, pytest
├── pytest.ini                    test paths, temp dir inside project, `integration` marker
├── CONTRIBUTING.md               rules for contributors
└── README.md                     setup and usage
```

`src/` is a plain folder (no `__init__.py`, no install): imports work because commands run from the project root (`pytest.ini` sets `pythonpath = .` for tests; notebooks add the root to `sys.path`).

## 2. Layers and data flow

```
                    config/settings.json ──► src/config.load_settings()
                                                   │ (paths resolved to absolute)
                                                   ▼
 data/raw/*.csv ──► DataLoader.run() ─────────────────────────► RFMAnalyzer.run() ──► export()
   (4 tables)        load → validate → clean → join              1,800 customers      outputs/rfm/*.csv
                     ├ rfm_orders (7,784 delivered orders)       scores + segment            │
                     ├ customers (cleaned)                             │                     │
                     └ transactions (16,083 delivered lines)           │                     │
                              │                ┌─────────────────────┤                     │
                              ▼                ▼                     ▼                     ▼
                     text_profiler (A)    clustering (R)        reporting (R)        api.py (O, read-only)
                     TF-IDF per segment   K-Means vs Ward       7 charts, CSV, TXT   serves the CSVs
                              └────────── all reachable from the menu in cli.py (O) ──────────┘
```

**Interfaces (CLI / API) never compute business logic themselves**; they call `src/` modules. The API only reads exported CSVs, so it can be started without reloading raw data.

## 3. Modules (public API)

### `src/customer_cleaning.py`
| Name | Purpose |
|---|---|
| `clean_customers(customers)` | copy with city spellings unified, gender → "Unknown", median age + `age_was_missing`, `age_group` from age; rows and order kept |
| `normalise_city(series)` | every spelling of a city → its most common form (title case if only capitals exist) |
| `cleaning_report(raw, cleaned)` | counts of fixes (cities, genders, ages, age groups) |

### `src/data_loader.py`
| Name | Purpose |
|---|---|
| `DataLoader(data_folder, snapshot_date)` | proposal §3.1 data loader |
| `.load()` | checks folder and the four files, reads them with `load_project_data()` |
| `.validate()` | required columns, unique keys, orders/lines/products/customers all link up, conflicting duplicate orders rejected, subtotal reconciliation reported |
| `.clean()` | `customers` (cleaned), `orders` (deduplicated headers), `rfm_orders` (= `prepare_rfm_orders` output) |
| `.join()` | `transactions`: delivered order lines + customer + product name/category/brand |
| `.run()` | all four steps; `.report` holds what was found and fixed |

The raw tables stay unmodified in `.tables`.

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
| `label_segments(scored_df)` | applies the segment rules to any table with `r/f/m_score` |
| `build_rfm(settings=None)` | raw CSVs → RFM → export (used by `python -m src.rfm_analysis`) |

Steps must run in order; calling one early raises `RuntimeError`. Inputs are never modified.

### `src/clustering.py`
| Name | Purpose |
|---|---|
| `BaseSegmenter` (abstract) | `fit_predict(features)`, `evaluate(features)`; subclasses `KMeansSegmenter`, `AgglomerativeSegmenter` |
| `prepare_features(customer_rfm)` | buyers only, `log1p` then `StandardScaler` |
| `compare_models(features, k_values)` | silhouette, Davies–Bouldin, Calinski–Harabasz, stability for every (model, k) |
| `choose_best(comparison, min_stability)` | best silhouette among stable configurations |
| `run_clustering(customer_rfm, settings)` | full comparison → `ClusteringResult` (profiles, segment × cluster table, agreement) |

### `src/text_profiler.py`
| Name | Purpose |
|---|---|
| `TextProfiler(phrases, use_stemming, stopwords)` | proposal §3.1 text profiler |
| `.preprocess(name)` | notebook 05 rules: lower-case, keep letters and digits, stopwords, optional stemming |
| `.build_documents(transactions, labels)` | one document per customer (tokens × quantity) |
| `.fit_transform()` | TF-IDF across customers |
| `.top_terms(n)` / `.distinctive_terms(n)` | per group: highest mean TF-IDF / volume-normalised lift > 1 |
| `profile_segments(transactions, customer_rfm)` | words, phrases (within one product name), category mix for every purchasing segment |
| `profile_groups(transactions, labels)` | same for any grouping (used to validate on age groups) |

### `src/reporting.py`
| Name | Purpose |
|---|---|
| `ReportBuilder(customer_rfm, summary, rfm_orders, output_dir, clustering, snapshot_date, text_profile)` | clustering and text profile optional |
| `.plot()` | segment overview, RFM distributions, spending by segment, monthly revenue, cluster comparison, segment × cluster, category mix |
| `.export_csv()` / `.write_summary()` / `.build()` | tables behind the charts; `report_summary.txt`; all three |

### `src/cli.py`
| Name | Purpose |
|---|---|
| `PipelineContext` | shared state: `settings`, `data` (raw tables), `rfm_orders`, `analyzer`, `loader`, cached `clustering_result` and `text_profile_result`, `output`; property `customer_rfm` |
| `RFMCli(settings, input_func, output)` | the menu; I/O injectable for tests |
| `OPTIONAL_STEPS` | menu slots 7–10 → module name, label, owner |
| `run_batch(settings)` / `main(argv)` | non-interactive run; argument parsing (exit code 0/1) |

Menu: 1 load+validate+clean · 2 RFM · 3 summary + suggested actions · 4 customer lookup · 5 segment listing · 6 export · 7 clustering · 8 text profiles · 9 report · 10 API · 0 exit. Every option runs missing prerequisites automatically. Reloading data or re-running RFM clears cached clustering and text profiles.

### `src/api.py`
| Endpoint (GET) | Returns |
|---|---|
| `/health` | `{"status": "ok", "results_available": bool}` |
| `/summary` | totals + per-segment table |
| `/segments` | name, size, %, suggested action, URL slug |
| `/segments/<name or slug>/customers?limit=50&offset=0` | members, highest monetary first; `limit` 1–500 |
| `/customers/<id>` | one customer (case-insensitive ID) |

Errors are JSON `{"error", "status"}`: 400 bad query, 404 unknown segment/customer/route, 405 non-GET, 503 results not exported yet. Binds to `127.0.0.1`. If Flask is not installed, `create_app` raises `RuntimeError` pointing to the CLI (the "CLI fallback").

## 4. Data contracts between modules

| Producer → consumer | Contract | Defined in |
|---|---|---|
| raw CSVs → `DataLoader` | 4 tables, columns and known issues | [DATA_DICTIONARY.md](DATA_DICTIONARY.md) |
| `DataLoader.rfm_orders` → RFM | `order_id, customer_id, order_datetime, net_product_revenue` (Delivered only; identical to `prepare_rfm_orders`) | [PHASE1_REVIEW.md](PHASE1_REVIEW.md) |
| RFM → clustering, NLP, reporting, API | `customer_rfm` (1 row/customer) + `segment_summary` | [RFM_SPEC.md §5](RFM_SPEC.md) |
| `DataLoader.transactions` → NLP | delivered order lines with `customer_id`, `product_name`, `category`, `quantity` | `tests/test_data_loader.py` |
| CLI → plug-in modules | `run_from_cli(context)` with `PipelineContext` | [PROJECT_PLAN.md §5.1](PROJECT_PLAN.md) |
| clustering, NLP → reporting | `ClusteringResult`, `TextProfileResult` | §3 |

## 5. Configuration (`config/settings.json`)

| Key | Value | Used by |
|---|---|---|
| `snapshot_date` | `"2026-10-01"` | data cut-off, RFM recency |
| `random_state` | `42` | clustering |
| `paths.raw_data` / `paths.rfm_output` | `data/raw` / `outputs/rfm` | loader / exports, API (other outputs sit next to `outputs/rfm`) |
| `rfm.score_groups`, `rfm.frequency_bins` | `5`, `[1, 2, 3, 5, 9]` | RFM scores |
| `clustering.k_range`, `stability_runs`, `subsample_fraction`, `min_stability` | `[3, 8]`, `10`, `0.8`, `0.8` | clustering comparison |
| `api.host`, `api.port` | `127.0.0.1`, `5000` | API |

## 6. Error handling

- Bad files / settings / input data → `FileNotFoundError` or `ValueError` with a specific message (raised in `src/`).
- Calling steps out of order (`RFMAnalyzer`, `DataLoader`, `TextProfiler`, segmenters) → `RuntimeError`.
- CLI catches these (`USER_ERRORS`), prints `Error: …` and keeps the menu running; `main()` returns exit code 1.
- API turns errors into JSON with an HTTP status; never a stack trace.

## 7. Design decisions

| Decision | Why |
|---|---|
| RFM on order headers (`subtotal − discount_amount`), not the flat file | flat-file per-line rounding differs by ≤ 0.02 per order; headers match the README rules |
| F uses fixed bands, R/M use rank quintiles | 45% of buyers have F = 1, so F quintiles are impossible; ranks make R/M groups exactly equal |
| Ties broken by `customer_id` | deterministic output, byte-identical across runs |
| Ordered rule table for segments | mutually exclusive segments, easy to read and test (125 score combinations tested) |
| Clustering picks the best silhouette **among stable** configurations | silhouette alone chose an agglomerative model that changed a lot on subsamples |
| NLP: one document per customer, not per segment | every segment buys all 38 products, so per-segment documents give every term the same IDF |
| `DataLoader` wraps the Phase 1 functions | one entry point with full validation, while `prepare_rfm_orders` stays the RFM contract |
| API reads exported CSVs | read-only by design, fast start, same numbers as the CLI export |
| Modules plug in via `run_from_cli(context)` | each owner worked on their own branch; integration needed no edits to `cli.py` |
| Notebooks committed without outputs | data terms keep customer identifiers out of the repo |

## 8. Tests (`pytest`)

| File | What | Data |
|---|---|---|
| `conftest.py`, `helpers_synthetic.py` | hand-checked orders; tiny raw-data project; synthetic RFM data with planted groups | built in code |
| `test_customer_cleaning.py`, `test_data_loader.py` | cleaning rules; every validation failure; Phase 1 equivalence | fixtures |
| `test_rfm_analysis.py`, `test_config.py` | RFM metrics, scores, every segment rule; settings | fixtures |
| `test_clustering.py`, `test_reporting.py` | class design, recovery of planted groups, selection rule; every chart, table and summary section | synthetic |
| `test_text_profiler.py` | preprocessing, planted interests, phrases, errors, menu option 8 | fixtures |
| `test_cli.py`, `test_api.py` | menu flows, cache reset, plug-ins, batch mode; every endpoint and error | tiny project |
| `test_integration*.py` (`-m integration`) | real generator → loader → RFM → CLI → API; clustering, NLP (incl. planted age preferences) and full menu flow 1, 2, 7, 8, 9 | generated in temp dir |
| `test_module_contracts.py` | every plugged module has `run_from_cli(context)` | — |

```powershell
.\.venv\Scripts\python.exe -m pytest -q                       # everything (~1 minute, 210 tests)
.\.venv\Scripts\python.exe -m pytest -q -m "not integration"  # fast unit tests only
```

## 9. Lab coverage (proposal §6) — where it is implemented

| Lab | Concept | Where |
|---|---|---|
| 01–03 | control flow, data structures | `cli.py` menu loop, dict dispatch, rule tables |
| 04 | functions, lambda, map/filter | `SEGMENT_RULES` lambdas, `label_segments`, text preprocessing functions |
| 05 | classes, encapsulation, inheritance, polymorphism | `DataLoader`, `RFMAnalyzer`, `TextProfiler`, `ReportBuilder`, `RFMCli`; abstract `BaseSegmenter` with two subclasses; polymorphic plug-ins via `run_from_cli` |
| 06 | files, JSON, exceptions, web API | CSV in/out, `settings.json`, error paths, Flask API |
| 07 | NumPy vectorisation | `np.searchsorted` F bands, `np.ceil` quintiles, `np.select` segments |
| 08 | Pandas | loading, cleaning, merging, grouping throughout `src/` |
| 09 | Matplotlib/Seaborn | `reporting.py`: 7 charts |
| 10–11 | ML model comparison | `clustering.py`: K-Means vs Ward, silhouette + stability — [RESULTS.md](RESULTS.md) |
| 12 | NLP (tokenisation, BoW, TF-IDF, n-grams) | notebook 05; `text_profiler.py` per-segment TF-IDF |
| 14 | documentation, modularity, tests, ethics | `docs/`, 210 tests, seeds, data and customer IDs kept out of Git |
