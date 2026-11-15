# Progress Tracker

Update this file whenever a task changes state. Newest log entry on top.
Legend: ✅ done · 🔄 in progress · ⏳ todo · ⛔ blocked · ❓ needs decision

## Phase status

| Phase | Owner | Branch | Status |
|---|---|---|---|
| 1 Data pipeline | Affan | `feature/affan-data-ingestion` | ✅ core done — gaps G1–G9 open ([review](PHASE1_REVIEW.md)) |
| 2 RFM engine | Osman | `rfm` | 🔄 spec agreed, Phase A in progress |
| 3 Clustering | Rafay | — | ⏳ waits on `customer_rfm.csv` |
| 4 NLP profiles | Affan | — | ⏳ waits on `customer_rfm.csv` |
| 5 Reporting | Rafay | — | ⏳ |
| 6 CLI + API | Osman | `rfm` | ⏳ |
| 7 Integration, docs, demo | all | — | ⏳ |

## Osman — `rfm` branch tasks

(IDs from [PROJECT_PLAN.md §7](PROJECT_PLAN.md))

| ID | Task | Status |
|---|---|---|
| — | Verify Phase 1 | ✅ 2026-11-15 |
| — | Project docs (CONTRIBUTING, PLAN, PROGRESS, PHASE1_REVIEW, RFM_SPEC) | ✅ 2026-11-15 |
| O1 | Agree RFM spec | ✅ 2026-11-15 |
| O2 | `RFMAnalyzer.calculate()` | ⏳ |
| O3 | `score()` + `assign_segments()` | ⏳ |
| O4 | Export `outputs/rfm/*.csv` | ⏳ |
| O5 | RFM unit tests | ⏳ |
| O6 | Notebook 03 | ⏳ |
| O7 | Settings JSON | ⏳ |
| O8 | CLI menu + `main.py` | ⏳ |
| O9 | Flask read-only API | ⏳ |
| O10 | Integration tests | ⏳ |

## Requests to other owners

| # | To | Request | Status |
|---|---|---|---|
| R1 | Affan | Fill `.gitignore` (`data/raw/`, `data/processed/`, `.venv/`, `__pycache__/`, `.ipynb_checkpoints/`, `outputs/` generated files) — G1 | ✅ done on `rfm` by Osman (Step 0) |
| R2 | Affan | Move customer cleaning + city fix into `src/` (G2, G3) | open |
| R3 | Affan | `DataLoader` class + data-quality tests (G4, G6) | open |
| R4 | team | Add `flask` and `pytest` to `requirements.txt` (needed by API and tests) | ✅ done on `rfm`: flask 3.1.3, pytest 9.2.0 |
| R5 | Affan | Correct order count (8,786) and repo URL in proposal/README (G9) | open |

## Open decisions

| # | Question | Options | Decided |
|---|---|---|---|
| D1 | RFM scoring + segment rules | see [RFM_SPEC.md](RFM_SPEC.md) | ✅ agreed 2026-11-15 |
| D2 | Commit the proposal docx to the repo? (contains names + roll numbers) | commit / keep local | ✅ commit (2026-11-15) |
| D3 | How do branches get combined at the end? | each owner opens PR to `main` / leader merges | — |

## Log

- **2026-11-15** — Osman: created `rfm` from `eb18928`. Verified Phase 1 in a clean 3.12 venv (`(7784, 4)` reproduced). Wrote CONTRIBUTING.md, PROJECT_PLAN, PROGRESS, PHASE1_REVIEW, RFM_SPEC draft.
- **≤ 2026-11-14** — Affan: Phase 1 ingestion, validation, notebooks 01–02, generator overwrite guard, pinned requirements, README setup.
