# Data Dictionary — Hearth & Co. synthetic dataset

Fills a gap in the Phase 1 docs: the README lists the files but not their columns. Facts below were read from `scripts/make_rich_dataset.py` and profiled on its output (seed 7, so every run gives the same data).

Store: Hearth & Co., online home & lifestyle shop · Period: 2024-10-01 → 2026-09-30 · Snapshot for RFM: 2026-10-01.
**Restricted:** academic use only; never commit these files (they are git-ignored).

## Files

| File | Rows × cols | Grain | Key |
|---|---|---|---|
| `data/raw/customers.csv` | 1,800 × 10 | one customer | `customer_id` |
| `data/raw/orders.csv` | 8,786 × 14 | one order **header** (30 rows are duplicates) | `order_id` after cleaning |
| `data/raw/order_items.csv` | 18,127 × 5 | one order line | `order_id` + `line_no` |
| `data/raw/products.csv` | 38 × 6 | one product | `product_id` |
| `data/processed/hearth_co_sales_flat.csv` | 18,127 × 31 | one order line joined with order, product and customer | `order_id` + `line_no` |

## customers.csv

| Column | Type | Nulls | Values / notes |
|---|---|---|---|
| `customer_id` | str | 0 | `C00001`–`C01800` |
| `customer_name` | str | 0 | synthetic; **not unique** (842 distinct) — never use as a key |
| `gender` | str | 47 | Female, Male, Non-binary |
| `age` | float | 54 | 18–72 |
| `age_group` | str | 54 | 18-24, 25-34, 35-44, 45-54, 55+ (missing together with `age`) |
| `city` | str | 0 | 14 cities; **36 values are upper-case with a trailing space** (e.g. `"SEATTLE "`) |
| `country` | str | 0 | USA, UK, Canada, Australia, Germany, UAE |
| `acquisition_channel` | str | 0 | Organic Search, Instagram, Facebook Ads, TikTok, Referral, Email Newsletter, Google Ads |
| `signup_date` | date str | 0 | 2024-10-01 → 2026-09-30; signups grow over time |
| `newsletter_opt_in` | bool | 0 | |

## orders.csv

| Column | Type | Nulls | Values / notes |
|---|---|---|---|
| `order_id` | str | 0 | `ORD-500001`…; **30 duplicated rows** (29 exact, 1 differs only in payment-method case) |
| `customer_id` | str | 0 | every customer has ≥ 1 order of some status |
| `order_datetime` | str `YYYY-MM-DD HH:MM` | 0 | parse with `pd.to_datetime`; a customer's first order is on their signup day |
| `device` | str | 0 | Mobile App, Mobile Web, Desktop |
| `payment_method` | str | 0 | 6 methods; **~2% lower-case** (e.g. `paypal`) |
| `coupon_code` | str | 6,287 | WELCOME10, BFCM25, SPRING15, SUMMER10, LOYAL20, FREESHIP; empty = no coupon |
| `discount_pct` | int | 0 | 0, 10, 15, 20, 25 (FREESHIP = 0%) |
| `subtotal` | float | 0 | Σ(quantity × unit_price) of the lines — reconciles exactly |
| `discount_amount` | float | 0 | ≈ subtotal × pct (15 orders differ by 0.01 rounding) |
| `shipping_fee` | float | 0 | 0 (subtotal ≥ 75 or FREESHIP), 6.99 (USA/UK), 12.99 (others) |
| `order_total` | float | 0 | subtotal − discount_amount + shipping_fee (reconciles exactly) |
| `order_status` | str | 0 | Delivered / Returned / Cancelled (after dedup: 7,784 / 601 / 371) |
| `delivery_days` | float | 372 | 3–20; empty for Cancelled |
| `customer_rating` | float | 4,160 | 1–5; ~47% of order rows unrated (always empty for Cancelled) |

## order_items.csv

| Column | Type | Notes |
|---|---|---|
| `order_id` | str | joins to orders (no orphans) |
| `line_no` | int | 1–5 within an order; (`order_id`, `line_no`) unique |
| `product_id` | str | joins to products (no orphans) |
| `quantity` | int | 1–4 |
| `unit_price` | float | price actually charged; **2026 prices are list_price × 1.06** |

## products.csv

| Column | Type | Notes |
|---|---|---|
| `product_id` | str | `P001`–`P038` |
| `product_name` | str | 38 distinct names — the **only free text** in the dataset (NLP input) |
| `category` | str | Kitchen, Home Decor, Bath, Bedding, Stationery, Fitness, Electronics |
| `brand` | str | 6 brands |
| `list_price` | float | 7–119 (2024–2025 price) |
| `unit_cost` | float | list_price × (1 − margin), margin 35–60% |

## hearth_co_sales_flat.csv (convenience file)

All 31 columns of the joined tables (duplicate orders dropped, `list_price` dropped) plus:
`line_revenue = quantity × unit_price × (1 − discount_pct/100)` and `line_profit = line_revenue − quantity × unit_cost`.
Contains **all statuses** (Delivered 16,083 / Returned 1,273 / Cancelled 771 lines). Per-line rounding makes order sums differ from `subtotal − discount_amount` by up to 0.02 → **use `orders.csv` for money totals**.

## Business rules applied downstream

| Rule | Where |
|---|---|
| Normalise payment-method case, drop exact duplicate order rows | `clean_order_headers` (Phase 1) |
| Only Delivered orders count; revenue = subtotal − discount_amount; shipping excluded | `prepare_rfm_orders` (Phase 1) |
| Customers with no Delivered order → "No Qualifying Purchase" (100 customers) | `RFMAnalyzer` |
| Gender → "Unknown", age → median, age_group from age, `age_was_missing` flag | `clean_customers` (`src/customer_cleaning.py`) |
| City case/whitespace fix (26 spellings → 14 cities) | `clean_customers` |

## Patterns built into the generator

The generator plants these on purpose (comments in `make_rich_dataset.py`). They are useful for checking whether segments, clusters and reports find something real — but the generator does **not** save each customer's hidden behaviour label, so there is no ground truth for clustering accuracy.

1. **Category preference by age**: 18–24 lean Electronics/Stationery/Fitness; 45+ lean Kitchen/Bath/Bedding.
2. **Retention by channel**: Referral and Email Newsletter customers are more often loyal/champions; TikTok the least.
3. **Late delivery → churn**: at-risk customers' last orders are delivered later, rated lower and returned more often.
4. **2026 price rise** of 6%.
5. **Seasonality**: November–December peaks, Black Friday/Cyber Monday spike (×3.5), January–February dip, weekends +15%.
6. Hidden behaviour mix (not in the files): one-time 619, loyal 342, at-risk 337, hibernating 297, champion 205.

## Notes for analysis

- **NLP:** only 38 product names (2–4 words each). Every segment buys all of them, so one document per segment gives every term the same IDF; `src/text_profiler.py` therefore uses one document per customer and averages per segment (see RESULTS.md §5).
- **Clustering:** R/F/M are heavily skewed (F median 2, max 28; M max 5,519) → `log1p` before scaling; exclude the 100 non-buyers.
- **Reporting:** use `DataLoader.customers` (cleaned) for demographic charts, and orders, not the flat file, for revenue.
