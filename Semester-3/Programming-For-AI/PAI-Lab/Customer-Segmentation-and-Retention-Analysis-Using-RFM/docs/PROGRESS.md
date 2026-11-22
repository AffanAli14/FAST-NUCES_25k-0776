# Progress Tracker

Update this file whenever a task changes state. Newest log entry on top.
Legend: ✅ done · 🔄 in progress · ⏳ todo · ⛔ blocked · ❓ needs decision

## Phase status

| Phase | Owner | Branch | Status |
|---|---|---|---|
| 1 Data pipeline | Affan | `feature/affan-data-ingestion` | ✅ core done — gaps open ([review](PHASE1_REVIEW.md)) |
| 2 RFM engine | Osman | `rfm` | ✅ done · pushed to `origin/rfm` (`9a814c4`) — engine, spec, tests, notebook 03 |
| 3 Clustering | Rafay | `feature/rafay-clustering-reporting` | ✅ done · pushed (`816063a`) — K-Means k=4 chosen ([RESULTS](RESULTS.md)) |
| 4 NLP profiles | Affan | — | ⏳ unblocked — join verified by `test_nlp_input_join_is_complete` |
| 5 Reporting | Rafay | `feature/rafay-clustering-reporting` | ✅ done · pushed (`816063a`) — 6 charts, CSVs, text summary |
| 6 CLI + API | Osman | `rfm` | ✅ done · pushed to `origin/rfm` — menu with slots for 7–9, read-only API |
| 7 Integration, docs, demo | team | `main` | ⏳ — follow [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md) |

## Osman — `rfm` branch tasks (complete)

(IDs from [PROJECT_PLAN.md §7](PROJECT_PLAN.md))

| ID | Task | Status |
|---|---|---|
| — | Verify Phase 1 | ✅ 2026-11-15 |
| — | Project docs (CONTRIBUTING, PLAN, PROGRESS, PHASE1_REVIEW, RFM_SPEC) | ✅ 2026-11-15 |
| O1 | Agree RFM spec | ✅ 2026-11-15 |
| O2 | `RFMAnalyzer.calculate()` | ✅ 2026-11-15 |
| O3 | `score()` + `assign_segments()` | ✅ 2026-11-15 — counts in RFM_SPEC §4 |
| O4 | Export `outputs/rfm/*.csv` | ✅ 2026-11-15 |
| O5 | RFM unit tests | ✅ 2026-11-15 — `tests/test_rfm_analysis.py`, `tests/test_config.py` |
| O6 | Notebook 03 | ✅ 2026-11-15 — executes cleanly; committed without outputs |
| O7 | Settings JSON | ✅ 2026-11-15 — `config/settings.json`, `src/config.py` |
| O8 | CLI menu + `main.py` | ✅ 2026-11-15 — `src/cli.py`; plug-in hook in PLAN §5.1 |
| O9 | Flask read-only API | ✅ 2026-11-15 — `src/api.py`, checked over real HTTP |
| O10 | Integration tests | ✅ 2026-11-15 — `tests/test_integration.py`, `tests/test_module_contracts.py` |
| O11 | Architecture, data dictionary, integration guide; push `rfm` | ✅ 2026-11-15 — pushed to `origin/rfm` (`9a814c4`) |

Test suite at hand-off: **110 passed, 3 skipped** (the skips are teammates' modules not on this branch yet).

## Rafay — `feature/rafay-clustering-reporting` tasks (complete)

Branched from `rfm` (`9a814c4`). Work done for Rafay during his emergency, pushed via his account as agreed with the instructor — on `origin/feature/rafay-clustering-reporting` at `816063a` (2026-11-15).

| Task | Status |
|---|---|
| `src/clustering.py` — `BaseSegmenter` → `KMeansSegmenter`, `AgglomerativeSegmenter`; comparison over k = 3–8; subsample stability; stability-aware selection; cluster profiles; segment × cluster table; menu option 7 | ✅ 2026-11-15 |
| `src/reporting.py` — `ReportBuilder` (`plot`, `export_csv`, `write_summary`, `build`); 6 charts; menu option 9 | ✅ 2026-11-15 |
| Evaluation tests — `tests/test_clustering.py`, `tests/test_reporting.py`, `tests/test_integration_clustering_reporting.py` | ✅ 2026-11-15 |
| Results docs — [RESULTS.md](RESULTS.md) | ✅ 2026-11-15 |

Test suite on this branch: **145 passed, 1 skipped** (the skip is Affan's text profiler).

## Requests to other owners

| # | To | Request | Status |
|---|---|---|---|
| R1 | Affan | Fill `.gitignore` (G1) | ✅ done on `rfm` by Osman (Step 0) |
| R2 | Affan | Move customer cleaning + city fix into `src/` (G2, G3) | open |
| R3 | Affan | `DataLoader` class + data-quality tests (G4, G6) | open |
| R4 | team | Add `flask` and `pytest` to `requirements.txt` | ✅ done on `rfm`: flask 3.1.3, pytest 9.2.0 |
| R5 | Affan | Correct order count (8,786) and repo URL in proposal/README (G9) | open |
| R6 | Affan | Clear outputs of notebooks 01–02 before they reach `main` — they show customer IDs/names (G12) | open |
| R7 | README owner | Add run/API/test sections and doc links; clone `main` instead of the feature branch (G13, text in INTEGRATION_GUIDE §7) | open |
| R8 | Rafay | Implement `src/clustering.py`, `src/reporting.py` with `run_from_cli(context)`; evaluation tests | ✅ on `feature/rafay-clustering-reporting` |
| R9 | Affan | Implement `src/text_profiler.py` with `run_from_cli(context)` | open |

## Open decisions

| # | Question | Options | Decided |
|---|---|---|---|
| D1 | RFM scoring + segment rules | see [RFM_SPEC.md](RFM_SPEC.md) | ✅ agreed 2026-11-15 |
| D2 | Commit the proposal docx to the repo? (contains names + roll numbers) | commit / keep local | ✅ commit (2026-11-15) |
| D3 | How do branches get combined at the end? | each owner opens PR to `main` / leader merges | Rafay does integration; merge order in INTEGRATION_GUIDE §2 |
| D4 | CLI plug-in hook `run_from_cli(context)` and module names (PLAN §5.1) | confirm / propose other | ✅ used by clustering + reporting; Affan to use for text profiler |

## Log

- **2026-11-15** — Both branches on GitHub: `rfm` (`9a814c4`, Osman's account) and `feature/rafay-clustering-reporting` (`816063a`, Rafay's account). Remaining: Affan's NLP module + Phase 1 gaps, then merge into `main` (INTEGRATION_GUIDE §2), report and demo.

- **2026-11-15** — Rafay (`feature/rafay-clustering-reporting`): clustering comparison (K-Means vs Ward, k 3–8, silhouette + subsample stability → K-Means k=4, silhouette 0.395, ARI 0.98), report with 6 charts + CSVs + summary, evaluation and real-data tests, RESULTS.md. Settings gained a `clustering` section.

- **2026-11-15** — Osman: Phase E — integration tests on the real generated dataset (Phase 1 → RFM → CLI batch → API, segment-count regression, clustering/NLP hand-off checks), module-contract tests for teammates' plug-ins. New docs: ARCHITECTURE, DATA_DICTIONARY, INTEGRATION_GUIDE. Dry-run merges into `main` are conflict-free. 110 passed, 3 skipped. `rfm` complete.
- **2026-11-15** — Osman: Phase D — read-only Flask API on 127.0.0.1 (`/health`, `/summary`, `/segments`, `/segments/<name>/customers`, `/customers/<id>`); JSON errors; 503 until results exist; CLI fallback when Flask is missing. Menu option 10 live.
- **2026-11-15** — Osman: Phase C — menu CLI (`python main.py`, `--batch`, `--settings`); slots 7–10 for plug-ins via `run_from_cli(context)`.
- **2026-11-15** — Osman: Phase B — 61 unit tests on hand-checked fixtures; `label_segments()` extracted; notebook 03; pytest temp files kept on E.
- **2026-11-15** — Osman: Phase A — `RFMAnalyzer`, `src/config.py`, `config/settings.json`. 7 segments all within 3–40%; totals reconcile; deterministic.
- **2026-11-15** — Osman: Step 0 — `.gitignore`, flask + pytest pinned, docs + proposal committed.
- **2026-11-15** — Osman: created `rfm` from `eb18928`; verified Phase 1 (`(7784, 4)` reproduced).
- **≤ 2026-11-14** — Affan: Phase 1 ingestion, validation, notebooks 01–02, generator overwrite guard, pinned requirements, README setup.
