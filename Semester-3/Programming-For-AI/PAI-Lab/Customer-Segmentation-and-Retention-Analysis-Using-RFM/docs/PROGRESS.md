# Progress Tracker

Update this file whenever a task changes state. Newest log entry on top.
Legend: ✅ done · 🔄 in progress · ⏳ todo · ⛔ blocked · ❓ needs decision

## Phase status

| Phase | Owner | Branch | Status |
|---|---|---|---|
| 1 Data pipeline | Affan | `feature/affan-data-ingestion` | ✅ core done — gaps G1–G9 open ([review](PHASE1_REVIEW.md)) |
| 2 RFM engine | Osman | `rfm` | ✅ Phases A–B done — engine, 61 passing tests, notebook 03 |
| 3 Clustering | Rafay | — | ⏳ unblocked: run `python -m src.rfm_analysis` on `rfm` for input |
| 4 NLP profiles | Affan | — | ⏳ unblocked: segment labels in `customer_rfm.csv` |
| 5 Reporting | Rafay | — | ⏳ |
| 6 CLI + API | Osman | `rfm` | ✅ CLI (Phase C) + API (Phase D) done |
| 7 Integration, docs, demo | all | — | ⏳ |

## Osman — `rfm` branch tasks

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
| O8 | CLI menu + `main.py` | ✅ 2026-11-15 — `src/cli.py`, 19 CLI tests; plug-in hook in PLAN §5.1 |
| O9 | Flask read-only API | ✅ 2026-11-15 — `src/api.py`, 21 API tests, checked over real HTTP |
| O10 | Integration tests | ⏳ |

## Requests to other owners

| # | To | Request | Status |
|---|---|---|---|
| R1 | Affan | Fill `.gitignore` (`data/raw/`, `data/processed/`, `.venv/`, `__pycache__/`, `.ipynb_checkpoints/`, `outputs/` generated files) — G1 | ✅ done on `rfm` by Osman (Step 0) |
| R2 | Affan | Move customer cleaning + city fix into `src/` (G2, G3) | open |
| R3 | Affan | `DataLoader` class + data-quality tests (G4, G6) | open |
| R4 | team | Add `flask` and `pytest` to `requirements.txt` (needed by API and tests) | ✅ done on `rfm`: flask 3.1.3, pytest 9.2.0 |
| R5 | Affan | Correct order count (8,786) and repo URL in proposal/README (G9) | open |
| R6 | Affan | Clear outputs of notebooks 01–02 before they reach `main` — they show customer IDs/names (G12) | open |

## Open decisions

| # | Question | Options | Decided |
|---|---|---|---|
| D1 | RFM scoring + segment rules | see [RFM_SPEC.md](RFM_SPEC.md) | ✅ agreed 2026-11-15 |
| D2 | Commit the proposal docx to the repo? (contains names + roll numbers) | commit / keep local | ✅ commit (2026-11-15) |
| D3 | How do branches get combined at the end? | each owner opens PR to `main` / leader merges | — |
| D4 | CLI plug-in hook `run_from_cli(context)` and module names (PLAN §5.1) | confirm / propose other | Rafay + Affan to confirm |

## Log

- **2026-11-15** — Osman: Phase D — read-only Flask API on 127.0.0.1 (`/health`, `/summary`, `/segments`, `/segments/<name>/customers`, `/customers/<id>`); JSON errors; 503 until results exist; CLI fallback when Flask is missing. Menu option 10 now live. 101 tests passing.

- **2026-11-15** — Osman: Phase C — menu CLI (`python main.py`, `--batch`, `--settings`): load/validate, RFM, summary + actions, customer lookup, segment listing, export; slots 7–10 for teammates' modules / API via `run_from_cli(context)`. Errors are reported and the menu continues. 80 tests passing; checked by hand on the real dataset.

- **2026-11-15** — Osman: Phase B — 61 unit tests (hand-checked fixtures: ties, single buyer, no-purchase, snapshot-day order, every segment rule and precedence, all 125 score combinations, config errors). Extracted `label_segments()` for direct rule testing (outputs unchanged). Notebook 03 added. pytest temp files kept on E (`.pytest_tmp/`).

- **2026-11-15** — Osman: Phase A — `src/rfm_analysis.py` (RFMAnalyzer), `src/config.py`, `config/settings.json`. 1,800 customers scored; 7 segments all within 3–40%; totals reconcile; deterministic.
- **2026-11-15** — Osman: Step 0 — `.gitignore` (data, outputs, venv), flask + pytest pinned, docs + proposal committed.
- **2026-11-15** — Osman: created `rfm` from `eb18928`. Verified Phase 1 in a clean 3.12 venv (`(7784, 4)` reproduced). Wrote CONTRIBUTING.md, PROJECT_PLAN, PROGRESS, PHASE1_REVIEW, RFM_SPEC draft.
- **≤ 2026-11-14** — Affan: Phase 1 ingestion, validation, notebooks 01–02, generator overwrite guard, pinned requirements, README setup.
