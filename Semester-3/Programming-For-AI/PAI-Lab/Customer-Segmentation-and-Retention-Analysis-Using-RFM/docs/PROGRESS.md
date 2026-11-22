# Progress Tracker

Update this file whenever a task changes state. Newest log entry on top.
Legend: ✅ done · 🔄 in progress · ⏳ todo · ⛔ blocked · ❓ needs decision

## Phase status

All feature branches are merged into `main` (PRs #2–#5). Final fixes are on `final-testing-fixes`.

| Phase | Owner | Status |
|---|---|---|
| 1 Data pipeline | Affan | ✅ done — Phase 1 functions + `DataLoader` and customer cleaning (final fixes) |
| 2 RFM engine | Osman | ✅ done — engine, spec, tests, notebook 03 |
| 3 Clustering | Rafay | ✅ done — K-Means k=4 chosen ([RESULTS](RESULTS.md)) |
| 4 NLP profiles | Affan | ✅ done — notebook 05 analysis + `src/text_profiler.py` per-segment profiles (final fixes) |
| 5 Reporting | Rafay | ✅ done — 7 charts, CSVs, text summary incl. product interests |
| 6 CLI + API | Osman | ✅ done — menu options 1–10, read-only API |
| 7 Integration, testing, docs | Osman | ✅ merged by Affan; final testing and fixes on `final-testing-fixes` |
| 8 Report and demo | team | ⏳ |

Test suite on `final-testing-fixes`: **210 passed**, 0 skipped. All five notebooks run top to bottom.

## Final testing and fixes (`final-testing-fixes`, Osman)

Full check of merged `main` (`f78a917`): 145 tests passed, notebooks, CLI, API and module scripts all worked. Gaps found and fixed:

| # | Gap | Fix |
|---|---|---|
| F1 | NLP only analysed the 38 product names; no link to segments, no `src/` module, menu option 8 unavailable | `src/text_profiler.py`: `TextProfiler` (`preprocess`, `fit_transform`, `top_terms`, `distinctive_terms`) using notebook 05's preprocessing; one TF-IDF document per customer, profiles per segment; menu option 8; tests incl. recovery of the generator's planted age-group preferences |
| F2 | Notebooks 01 and 02 committed with outputs showing ~120 customer IDs and names (G12) | Outputs cleared (code and text unchanged); 05 cleared as well |
| F3 | Customer cleaning only in notebook 02; 36 city names like `"SEATTLE "` never cleaned (G2, G3) | `src/customer_cleaning.py` `clean_customers()` + tests |
| F4 | No `DataLoader` class or data-quality tests (G4, G6) | `src/data_loader.py` `DataLoader` (`load`, `validate`, `clean`, `join`) wrapping the Phase 1 functions; schema, key and referential checks; tests |
| F5 | Report did not include NLP results | Category-mix chart, CSVs and a product-interests section in `report_summary.txt` |
| F6 | Cached clustering was not cleared when data was reloaded or RFM re-run (stale report possible) | CLI clears cached clustering and text profiles on reload / re-run; tested |
| F7 | Notebook 05 only worked when started from `notebooks/`; notebook 04 missing | Path fixed; new notebook 04 (clustering and report walkthrough) |
| F8 | README cloned the feature branch; no run / API / test instructions (G13) | README updated |
| F9 | Generator `Pandas4Warning` (G8) | `day_of_week`; generated files byte-for-byte identical |
| F10 | Docs described the pre-merge state | PROGRESS, PLAN, ARCHITECTURE, INTEGRATION_GUIDE, PHASE1_REVIEW, DATA_DICTIONARY, RESULTS, CONTRIBUTING updated |

Not changed: the proposal `.docx` still says "8,816 order rows" (actual 8,786, G9); it is the submitted proposal, so it is left as submitted.

## Completed work by owner

**Osman (`rfm`):** RFM engine and spec, settings, menu CLI, read-only API, unit and integration tests, notebook 03, architecture / data dictionary / integration docs; final testing and fixes.

**Rafay (`feature/rafay-clustering-reporting`, done for Rafay during his emergency as agreed with the instructor):** clustering comparison with stability-aware selection, report builder and charts, evaluation tests, RESULTS.md.

**Affan (`feature/affan-data-ingestion`, `feature/affan-nlp`):** dataset generator, data ingestion and validation, notebooks 01, 02 and 05 (exploration, cleaning, NLP analysis), merge of all branches into `main`.

## Requests to other owners

| # | To | Request | Status |
|---|---|---|---|
| R1 | Affan | Fill `.gitignore` (G1) | ✅ done on `rfm`; extended by Affan |
| R2 | Affan | Move customer cleaning + city fix into `src/` (G2, G3) | ✅ F3 |
| R3 | Affan | `DataLoader` class + data-quality tests (G4, G6) | ✅ F4 |
| R4 | team | Add `flask` and `pytest` to `requirements.txt` | ✅ done on `rfm` |
| R5 | Affan | Correct order count and repo URL in proposal/README (G9) | ✅ README; proposal left as submitted |
| R6 | Affan | Clear outputs of notebooks 01–02 (G12) | ✅ F2 |
| R7 | README owner | Run / API / test sections; clone `main` (G13) | ✅ F8 |
| R8 | Rafay | Clustering and reporting modules with `run_from_cli(context)` | ✅ |
| R9 | Affan | `src/text_profiler.py` with `run_from_cli(context)` | ✅ F1 |

## Open decisions

| # | Question | Decided |
|---|---|---|
| D1 | RFM scoring + segment rules | ✅ agreed 2026-11-15 |
| D2 | Commit the proposal docx | ✅ committed |
| D3 | How branches are combined | ✅ PRs merged into `main` by Affan |
| D4 | CLI plug-in hook `run_from_cli(context)` | ✅ used by clustering, text profiles, reporting, API |
| D5 | Merge `final-testing-fixes` into `main` | ⏳ via pull request after team review |

## Log

- **2026-11-22** — Osman: final testing on merged `main` and fixes F1–F10 on `final-testing-fixes`. 210 tests passing; all notebooks run from `notebooks/` and from the project root; full menu flow (options 1–10) checked on the real dataset.
- **≤ 2026-11-22** — Affan: notebooks 01–02 updated, notebook 05 NLP analysis, `.gitignore` rules; merged all branches into `main` (PRs #2–#5).
- **2026-11-15** — Both branches on GitHub: `rfm` (Osman's account) and `feature/rafay-clustering-reporting` (Rafay's account).
- **2026-11-15** — Rafay (`feature/rafay-clustering-reporting`): clustering comparison (K-Means vs Ward, k 3–8, silhouette + subsample stability → K-Means k=4, silhouette 0.395, ARI 0.98), report with 6 charts + CSVs + summary, evaluation and real-data tests, RESULTS.md.
- **2026-11-15** — Osman: Phase E — integration tests on the real generated dataset, module-contract tests; ARCHITECTURE, DATA_DICTIONARY, INTEGRATION_GUIDE.
- **2026-11-15** — Osman: Phase D — read-only Flask API on 127.0.0.1; menu option 10.
- **2026-11-15** — Osman: Phase C — menu CLI (`python main.py`, `--batch`, `--settings`); plug-in slots via `run_from_cli(context)`.
- **2026-11-15** — Osman: Phase B — unit tests on hand-checked fixtures; notebook 03.
- **2026-11-15** — Osman: Phase A — `RFMAnalyzer`, settings; 7 segments, totals reconcile, deterministic.
- **2026-11-15** — Osman: Step 0 — `.gitignore`, flask + pytest pinned, docs + proposal committed.
- **2026-11-15** — Osman: created `rfm` from `eb18928`; verified Phase 1 (`(7784, 4)` reproduced).
- **≤ 2026-11-14** — Affan: Phase 1 ingestion, validation, notebooks 01–02, generator overwrite guard, pinned requirements, README setup.
