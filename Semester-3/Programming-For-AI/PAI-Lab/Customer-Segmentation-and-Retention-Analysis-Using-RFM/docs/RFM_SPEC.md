# RFM Specification — metrics, scores and segments

Owner: Muhammad Osman Abbasi · Status: **Agreed** (Osman, 2026-11-15) · Last updated: 2026-11-15

This is the "document scoring decisions" deliverable from the proposal (§7). Anything marked *Decision* must not change without updating this file.

## 1. Input

Output of `src.data_validation.prepare_rfm_orders(orders, customers)` (Phase 1) — one row per **Delivered** order, columns
`order_id, customer_id, order_datetime, net_product_revenue`. Plus the full `customers` table, so customers with no qualifying order are kept.

## 2. Metrics (fixed by the proposal)

| Metric | Definition |
|---|---|
| Snapshot | `2026-10-01` (00:00) |
| **Recency (R)** | Whole days from the *date* of the customer's latest delivered order to the snapshot date. Time of day ignored. Minimum observed = 1. |
| **Frequency (F)** | Number of distinct delivered `order_id`s. |
| **Monetary (M)** | Sum of `net_product_revenue` (subtotal − recorded discount, shipping excluded), rounded to 2 dp. |

Observed on the generated data (1,700 purchasing customers): R 1–728 days (median 161); F 1–28 (median 2; 758 customers have F = 1); M 6.3–5,519.3 (median 327.1).

## 3. Scores (1–5, higher = better)

*Decision S1 — Recency and Monetary use quintiles.* Rank customers (ties broken by `customer_id` so results are deterministic: among tied customers the smaller ID gets the lower score), then split into five equal-sized groups with `pd.qcut(rank, 5)`.
R is reversed: most recent quintile = 5. Approximate edges on current data: R ≤ 48 / 118 / 209 / 357 days; M ≤ 82 / 203 / 496 / 1060.

*Decision S2 — Frequency uses fixed thresholds*, because 45% of customers have F = 1 and quintiles would be undefined:

| F (orders) | 1 | 2 | 3–4 | 5–8 | 9+ |
|---|---|---|---|---|---|
| F score | 1 | 2 | 3 | 4 | 5 |
| customers | 758 | 144 | 211 | 335 | 252 |

Also stored: `rfm_code` (e.g. `"545"`) and `rfm_total` (R+F+M, 3–15).

## 4. Segments (mutually exclusive, first matching rule wins)

*Decision S3 — precedence order:*

| # | Segment | Rule | Suggested action |
|---|---|---|---|
| 0 | No Qualifying Purchase | no delivered order | Welcome / first-purchase offer |
| 1 | Champions | R ≥ 4 and F ≥ 4 and M ≥ 4 | Reward, early access, referral ask |
| 2 | Loyal | F ≥ 4 and R ≥ 3 | Loyalty programme, upsell |
| 3 | New | F = 1 and R ≥ 4 | Onboarding sequence, second-order incentive |
| 4 | At Risk | R ≤ 2 and F ≥ 3 | Personal win-back, survey why they left |
| 5 | Inactive | R ≤ 2 | Low-cost re-engagement, or let go |
| 6 | Needs Attention | everything else | Targeted category offers |

Guard rail: if any segment holds < 3% or > 40% of customers, thresholds are revisited and the change is logged below.

**Results on the generated dataset (2026-11-15, `python -m src.rfm_analysis`)** — all within the guard rail, no threshold changes:

| Segment | Customers | % customers | Revenue | % revenue | Mean R (days) | Mean F | Mean M |
|---|---|---|---|---|---|---|---|
| Champions | 364 | 20.22 | 651,036.74 | 58.68 | 44.5 | 12.3 | 1,788.56 |
| Loyal | 144 | 8.00 | 132,407.63 | 11.93 | 149.7 | 7.1 | 919.50 |
| New | 246 | 13.67 | 36,485.23 | 3.29 | 59.0 | 1.0 | 148.31 |
| At Risk | 185 | 10.28 | 118,531.92 | 10.68 | 323.4 | 4.6 | 640.71 |
| Inactive | 495 | 27.50 | 85,088.77 | 7.67 | 414.1 | 1.2 | 171.90 |
| Needs Attention | 266 | 14.78 | 85,885.63 | 7.74 | 146.9 | 2.1 | 322.88 |
| No Qualifying Purchase | 100 | 5.56 | 0.00 | 0.00 | — | 0 | 0.00 |
| **Total** | **1,800** | 100 | **1,109,435.92** | 100 | | | |

Verified: revenue and order totals reconcile with `prepare_rfm_orders` (1,109,435.92 / 7,784 orders); R and M groups hold exactly 340 customers each; an independent re-implementation of the rules gives 0 mismatches; output is byte-identical across runs.

## 4a. Implementation

`src/rfm_analysis.py` → `RFMAnalyzer(snapshot_date, frequency_bins, score_groups)` with `calculate() → score() → assign_segments()` (or `run()`), `summary()`, `get_customer(id)`, `export(dir)`; `RFMAnalyzer.from_settings(load_settings())`. Settings live in `config/settings.json`, loaded by `src/config.py`.
Quintiles are computed as `ceil(rank × 5 / n)` (equivalent to `qcut` on ranks, but also valid when fewer than 5 customers are present).

## 5. Output contract (consumed by clustering, NLP, reporting, CLI and API)

`outputs/rfm/customer_rfm.csv` — one row per customer (all 1,800):

| column | type | note |
|---|---|---|
| `customer_id` | str | key |
| `last_order_date` | date | empty for no-purchase |
| `recency_days`, `frequency`, `monetary` | int / int / float | empty / 0 / 0.0 for no-purchase |
| `r_score`, `f_score`, `m_score` | int 1–5 | empty for no-purchase |
| `rfm_code`, `rfm_total` | str / int | |
| `segment` | str | one of §4 |

Also `outputs/rfm/segment_summary.csv`: segment, customers, % customers, revenue, % revenue, mean R/F/M, suggested action.
Clustering (Rafay) uses `recency_days, frequency, monetary` for purchasing customers only, log1p-transformed and scaled.

## 6. Change log

| Date | Change | Agreed by |
|---|---|---|
| 2026-11-15 | Initial draft | Osman |
| 2026-11-15 | S1–S3 approved | Osman |
