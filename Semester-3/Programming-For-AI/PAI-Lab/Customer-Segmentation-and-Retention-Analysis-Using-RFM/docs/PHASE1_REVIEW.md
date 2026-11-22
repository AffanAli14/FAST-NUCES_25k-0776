# Phase 1 Review — Data Pipeline (owner: Affan Ali)

Reviewed: 2026-11-15 by Osman, on branch `rfm` at commit `eb18928` (identical to `feature/affan-data-ingestion`).
Method: fresh Python 3.12 venv with pinned `requirements.txt`, dataset regenerated in an isolated folder, then `src/` functions run against it.

## Verdict

**Phase 1 core is done and reproducible.** The RFM input contract works and can be built on.
Some items the proposal assigns to the data pipeline are not yet in `src/` (see Gaps). None of them block the RFM work.

## What was verified

| Check | Expected | Result |
|---|---|---|
| Pinned deps install on Python 3.12 | installs | ✅ pandas 3.1.1, numpy 2.5.4, scikit-learn 1.9.1 |
| Generator runs | 5 CSVs | ✅ customers 1800×10, orders 8786×14, items 18127×5, products 38×6, flat 18127×31 |
| `load_project_data('data/raw')` | 4 tables | ✅ |
| `prepare_rfm_orders(...)` shape | (7784, 4) | ✅ (7784, 4) — matches README |
| Duplicate order rows removed | 8786 → 8756 | ✅ (29 exact + 1 that differed only by payment-method case) |
| Status split after cleaning | — | Delivered 7784 / Returned 601 / Cancelled 371 |
| Date range of qualifying orders | within Oct 2024 – Sep 2026 | ✅ 2024-10-01 → 2026-09-30 |
| Subtotal = Σ(qty × unit_price) | 0 mismatches | ✅ (notebook 01) |
| order_total = subtotal − discount + shipping | 0 mismatches | ✅ (notebook 01) |
| Unknown customer IDs / missing values / non-positive revenue | 0 | ✅ |
| Customers with ≥1 delivered order | — | 1700 of 1800 → **100 customers have no qualifying purchase** |
| Total monetary (delivered, ex-shipping) | — | 1,109,435.92 |

## RFM input contract (what Phase 1 hands to Phase 2)

`prepare_rfm_orders(orders, customers, snapshot_date="2026-10-01") -> DataFrame`, one row per delivered order:

| column | dtype | meaning |
|---|---|---|
| `order_id` | string | unique, e.g. `ORD-507028` |
| `customer_id` | string | e.g. `C01445`, always present in customers |
| `order_datetime` | datetime64 | ≤ end of snapshot day |
| `net_product_revenue` | float64 | `subtotal − discount_amount`, > 0, shipping excluded |

## Gaps vs. the proposal (for Affan to decide / schedule)

| # | Gap | Impact | Suggested owner |
|---|---|---|---|
| G1 | `.gitignore` is empty, but README and proposal say data is excluded from Git. A `git add .` would commit the restricted dataset and `.venv/`. | **High** (data licence) | Affan (owns repo setup) — or Osman with Affan's OK |
| G2 | Customer cleaning (gender → "Unknown", age median imputation, `age_group` refill, `age_was_missing` flag) exists only in notebook 02, not in `src/`. | Medium — Rafay's charts and segment profiles need clean demographics | Affan |
| G3 | City labels: 36 customers have values like `"SEATTLE "` (upper-case + trailing space). Not cleaned anywhere. | Medium — wrong city counts in reports | Affan |
| G4 | No `DataLoader` class (proposal §3.1: `load() / validate() / clean() / join()`). Current code is functional. | Medium — OOP marks (Lab 05) | Affan |
| G5 | `load_project_data` has no file-existence or required-column checks; `load_customers` is unused. | Low | Affan |
| G6 | No automated data-quality tests (proposal §7 assigns these to Affan). | Medium — marks for tests | Affan |
| G7 | `order_items`/`products` checks (orphans, line-total reconciliation) are notebook-only. Needed by NLP later. | Low | Affan |
| G8 | Generator emits a `Pandas4Warning` (`Timestamp.dayofweek`). Harmless. | Low | — |
| G9 | Proposal says "8,816 order rows"; actual is **8,786** (8,756 unique + 30 duplicates). Proposal repo URL points to `.../PAI-Lab/Project`, which does not exist. | Low — doc fix | Affan |
| G13 | Missing documentation: no column-level data dictionary (now provided in [DATA_DICTIONARY.md](DATA_DICTIONARY.md)); generator's planted patterns only in code comments (now documented there); README clone command targets `feature/affan-data-ingestion` instead of `main`; README has no run/API/test sections (suggested text in [INTEGRATION_GUIDE.md §7](INTEGRATION_GUIDE.md)). | Low | README owner |
| G12 | Notebooks 01 and 02 are committed **with outputs** that show ~120 customer IDs and names. The proposal (§5) says customer identifiers stay out of the public repository. Clearing outputs before commit fixes it. | Medium (data terms) | Affan |
| G10 | Discount audit found 15 orders where `discount_amount` differs from `subtotal × pct` by 0.01 (rounding). RFM uses the recorded amount — correct per README. | None | — |
| G11 | The flat file's `line_revenue` sums differ from order-level net revenue by ≤ 0.02 per order (per-line rounding). RFM must use `orders`, not the flat file. | None if followed | — |

## Resolution of the gaps (final testing, 2026-11-22)

| Gap | Status |
|---|---|
| G1 `.gitignore` | ✅ filled on `rfm`, extended by Affan |
| G2, G3 customer cleaning, city names | ✅ `src/customer_cleaning.py` |
| G4, G5 `DataLoader`, file/column checks | ✅ `src/data_loader.py` |
| G6 data-quality tests | ✅ `tests/test_customer_cleaning.py`, `tests/test_data_loader.py` |
| G7 items/products checks | ✅ in `DataLoader.validate()` |
| G8 generator warning | ✅ `day_of_week`; output byte-for-byte identical |
| G9 order count, repo URL | ✅ README; the submitted proposal is left unchanged |
| G10, G11 | no action needed (documented) |
| G12 notebook outputs with customer IDs | ✅ outputs cleared |
| G13 missing documentation | ✅ DATA_DICTIONARY, README |

## Notes for downstream modules

- 100 customers have no delivered order → RFM gives them the label **"No Qualifying Purchase"**; clustering should exclude them.
- 45% of purchasing customers (758) bought exactly once → frequency cannot use quintiles; see [RFM_SPEC.md](RFM_SPEC.md).
