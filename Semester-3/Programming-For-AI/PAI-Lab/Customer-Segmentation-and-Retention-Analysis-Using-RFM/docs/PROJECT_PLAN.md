# Project Plan — Customer Segmentation and Retention Analysis Using RFM

Source of truth for scope: `docs/PAI_project-documentation.docx` (proposal, submitted 20 Oct 2026). This file breaks it into buildable work.
Status of each task lives in [PROGRESS.md](PROGRESS.md). Technical structure: [ARCHITECTURE.md](ARCHITECTURE.md). Merging: [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md).

## 1. Goal in one paragraph

An offline, menu-driven Python app that loads the synthetic Hearth & Co. CSVs, cleans them, computes RFM per customer, assigns rule-based segments, compares K-Means vs agglomerative clustering, describes each segment's interests with TF-IDF on product names, and exports charts, CSVs and suggested retention actions. A read-only local Flask API exposes the results, with the CLI as fallback.

**Out of scope:** live store integration, automated marketing, deployment, recommendations, supervised churn prediction, images, external datasets, sentiment.

## 2. Team and ownership (proposal §7)

| Member | Roll | Owns |
|---|---|---|
| Affan Ali (leader) | 25K-0776 | Data loading, cleaning, joins; NLP text profiles; data-quality tests; dataset docs |
| Muhammad Osman Abbasi | 25K-0073 | RFM metrics & rules; CLI; local results API; integration tests; scoring docs |
| Abdur Rafay Ahmed | 25K-0048 | Clustering comparison; charts & exports; evaluation tests; results docs |

## 3. Pipeline

```
data/raw/*.csv
   │  Phase 1  DataLoader  (Affan)           src/data_loader.py (wraps data_ingestion, data_validation, customer_cleaning)
   ▼
rfm_orders (7784×4) + customers + items + products
   │  Phase 2  RFMAnalyzer  (Osman)           src/rfm_analysis.py
   ▼
customer_rfm (1800 rows: R,F,M, scores, segment)
   ├──► Phase 3  Segmenters (Rafay)          src/clustering.py   KMeans / Agglomerative, silhouette
   ├──► Phase 4  TextProfiler (Affan)        src/text_profiler.py TF-IDF of product names per segment
   ▼
Phase 5  ReportBuilder (Rafay)               src/reporting.py    charts, CSV exports, TXT summary
   ▼
Phase 6  Interfaces (Osman)                  src/cli.py (menu), src/api.py (Flask, read-only), main.py
   ▼
Phase 7  Integration tests, docs, demo (all) tests/
```

## 4. Planned modules and classes (proposal §3.1)

| File | Class / functions | Owner | Status |
|---|---|---|---|
| `src/data_ingestion.py` | `load_project_data()` (used by `DataLoader.load()`) | Affan | ✅ done |
| `src/data_validation.py` | `clean_order_headers`, `validate_order_headers`, `prepare_rfm_orders` | Affan | ✅ done |
| `src/data_loader.py` | `DataLoader`: `load()`, `validate()`, `clean()`, `join()`, `run()` | Affan | ✅ done (final fixes) |
| `src/customer_cleaning.py` | `clean_customers()`: demographics + city cleaning | Affan | ✅ done (final fixes) |
| `src/rfm_analysis.py` | `RFMAnalyzer(snapshot_date, frequency_bins, score_groups)`: `calculate()`, `score()`, `assign_segments()`, `run()`, `summary()`, `get_customer()`, `export()`; `build_rfm()` | Osman | ✅ done |
| `config/settings.json` + `src/config.py` | snapshot date, paths, F bands, seed; `load_settings()` | Osman | ✅ done |
| `src/clustering.py` | `BaseSegmenter` → `KMeansSegmenter`, `AgglomerativeSegmenter`: `fit_predict()`, `evaluate()`; `run_clustering()` | Rafay | ✅ done on `feature/rafay-clustering-reporting` |
| `src/text_profiler.py` | `TextProfiler`: `preprocess()`, `fit_transform()`, `top_terms()`, `distinctive_terms()` | Affan | ✅ done (notebook 05 + final fixes) |
| `src/reporting.py` | `ReportBuilder`: `plot()`, `export_csv()`, `write_summary()`, `build()` | Rafay | ✅ done on `feature/rafay-clustering-reporting` |
| `src/cli.py` + `main.py` | `RFMCli` menu, `PipelineContext`, `--batch` / `--settings` | Osman | ✅ done |
| `src/api.py` | Flask read-only: `/health`, `/summary`, `/segments`, `/segments/<name>/customers`, `/customers/<id>` | Osman | ✅ done |
| `tests/` | data-quality and NLP, RFM unit + CLI + API + integration + module contracts, evaluation | all | ✅ 210 tests |
| `notebooks/03_rfm_analysis.ipynb` | RFM walkthrough using `src/rfm_analysis.py` | Osman | ✅ done |

## 5. Interfaces between owners

- **Phase 1 → RFM:** `prepare_rfm_orders(orders, customers)` → columns `order_id, customer_id, order_datetime, net_product_revenue`. Details: [PHASE1_REVIEW.md](PHASE1_REVIEW.md).
- **RFM → everyone:** `outputs/rfm/customer_rfm.csv` and `RFMAnalyzer` in memory. Schema: [RFM_SPEC.md §5](RFM_SPEC.md).
- **Clustering input:** `recency_days, frequency, monetary` for the 1,700 purchasing customers; `log1p` then `StandardScaler`.
- **NLP input:** `order_items` ⨝ `products` ⨝ delivered orders ⨝ `customer_rfm.segment` → product names grouped by segment.

### 5.1 CLI plug-in hook — *proposed by Osman, teammates please confirm*

The menu (`python main.py`) already has entries for clustering (7), text profiles (8), report (9) and API (10). Until a module exists on the branch, its entry shows "(not available yet)". To plug in, the module only needs one module-level function:

```python
# e.g. src/clustering.py (Rafay), src/text_profiler.py (Affan), src/reporting.py (Rafay)
def run_from_cli(context):
    """Called by the menu after data is loaded and RFM has run."""
    rfm = context.customer_rfm          # DataFrame, one row per customer (RFM_SPEC §5)
    raw = context.data                  # dict: customers, orders, order_items, products
    orders = context.rfm_orders         # delivered orders (Phase 1 output)
    settings = context.settings         # config/settings.json, paths resolved
    context.output("text for the user") # print through the CLI
```

| Menu | Module name expected | Owner |
|---|---|---|
| 7 | `src.clustering` | Rafay |
| 8 | `src.text_profiler` | Affan |
| 9 | `src.reporting` | Rafay |
| 10 | `src.api` | Osman |

If a different module name is used, only the `OPTIONAL_STEPS` table at the top of `src/cli.py` needs to change.

## 6. Milestones (proposal §8) and where we are

| # | Milestone | Target | Coordinator | State on 2026-11-15 |
|---|---|---|---|---|
| 1 | Files load offline; schema & duplicate audit pass | 21–27 Oct | Affan | ✅ done (see review) |
| 2 | RFM scores & segments; NLP prototype; baseline clustering | 28 Oct–3 Nov | Osman | ✅ RFM + clustering done; NLP pending |
| 3 | Two models compared; text profiles, charts, exports end to end | 4–10 Nov | Rafay | ✅ clustering, charts, exports done; text profiles pending (Affan) |
| 4 | Edge-case tests; offline demo; local API; draft report | 11–16 Nov | all | 🔄 Osman's part done (edge-case tests, offline CLI demo, local API); report pending |
| 5 | Final integration, docs, cleanup, reproducible demo | 17 Nov | all | ✅ merged by Affan; final testing and fixes by Osman (`final-testing-fixes`); demo ⏳ |

**The schedule is compressed.** RFM was on the critical path; it is now done, so clustering, NLP-per-segment and reporting can proceed in parallel.

## 7. Osman's task breakdown (branch `rfm`) — all done 2026-11-15

| ID | Task | Depends on | Done when |
|---|---|---|---|
| O1 | Agree RFM_SPEC with team | — | Spec status = Agreed |
| O2 | `src/rfm_analysis.py` — `RFMAnalyzer.calculate()` | Phase 1 | R/F/M for 1,800 customers; 100 flagged no-purchase |
| O3 | `score()` + `assign_segments()` | O2 | Segment counts recorded in RFM_SPEC |
| O4 | Export `outputs/rfm/customer_rfm.csv` + `segment_summary.csv` | O3 | Files reproducible; shared with Rafay/Affan |
| O5 | `tests/test_rfm_analysis.py` — hand-built tiny fixtures (ties, single order, no-purchase, snapshot edge) | O3 | pytest green |
| O6 | `notebooks/03_rfm_analysis.ipynb` | O4 | Runs top to bottom |
| O7 | `config/settings.json` loader + exceptions | O2 | No hard-coded paths in CLI/API |
| O8 | `src/cli.py` + `main.py` menu | O4, later Rafay/Affan modules | Full pipeline from one menu |
| O9 | `src/api.py` Flask read-only + CLI fallback | O4 | Endpoints return JSON offline |
| O10 | `tests/test_integration.py` — generator → Phase 1 → RFM → CLI → API; `tests/test_module_contracts.py` for teammates' hooks | O9 | pytest green; teammates' modules checked automatically once merged |
| O11 | Architecture, data dictionary, integration guide; update PROGRESS / RFM_SPEC; push `rfm` only | O10 | docs complete; Osman pushes `rfm` |
