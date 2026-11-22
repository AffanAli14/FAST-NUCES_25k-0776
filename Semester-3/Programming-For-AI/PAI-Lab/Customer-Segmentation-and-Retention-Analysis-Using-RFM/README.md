# Customer Segmentation and Retention Analysis Using RFM

A Python customer-analytics project using RFM analysis,
machine-learning clustering and NLP for customer segmentation
(AL-2001 Programming for AI Lab, Fall 2026, FAST-NUCES Karachi).

It analyzes synthetic Hearth & Co. customer transactions:
validates and cleans the data, scores every customer on Recency,
Frequency and Monetary value, assigns retention segments, compares
K-Means and agglomerative clustering, profiles each segment's product
interests with TF-IDF, and exports charts, CSV files and suggested
actions. Everything runs offline.

| Member | Roll number | Part |
|---|---|---|
| Affan Ali (leader) | 25K-0776 | Data pipeline, NLP |
| Muhammad Osman Abbasi | 25K-0073 | RFM, CLI, local API, integration tests |
| Abdur Rafay Ahmed | 25K-0048 | Clustering, charts and report |

## Project Setup

### Requirements

- Python 3.12
- Git
- Visual Studio Code (recommended)

### 1. Clone the Repository

```powershell
git clone https://github.com/AffanAli14/FAST-NUCES_25k-0776.git
```

Navigate to:

```powershell
cd FAST-NUCES_25k-0776\Semester-3\Programming-For-AI\PAI-Lab\Customer-Segmentation-and-Retention-Analysis-Using-RFM
```

All commands below run from this project folder.

### 2. Create a Virtual Environment

```powershell
py -3.12 -m venv .venv
```

### 3. Install Dependencies

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 4. Generate the Dataset

```powershell
.\.venv\Scripts\python.exe scripts\make_rich_dataset.py
```

The generator creates:
- data/raw/customers.csv
- data/raw/orders.csv
- data/raw/order_items.csv
- data/raw/products.csv
- data/processed/hearth_co_sales_flat.csv

The generated datasets are synthetic and excluded
from Git. Do not rerun the generator while its
output files already exist (it stops with an error).

### 5. Verify the RFM Input

```powershell
.\.venv\Scripts\python.exe -c "from src.data_ingestion import load_project_data; from src.data_validation import prepare_rfm_orders; d = load_project_data('data/raw'); r = prepare_rfm_orders(d['orders'], d['customers']); print(r.shape)"
```

Expected output:

```
(7784, 4)
```

## Running the Analysis

### Interactive menu

```powershell
.\.venv\Scripts\python.exe main.py
```

| Option | What it does |
|---|---|
| 1 | Load, validate and clean the data |
| 2 | Run the RFM analysis |
| 3 | Segment summary with suggested actions |
| 4 | Look up one customer |
| 5 | List the top customers in a segment |
| 6 | Export RFM results |
| 7 | Clustering comparison (K-Means vs agglomerative) |
| 8 | Product-interest profiles per segment (TF-IDF) |
| 9 | Charts and report |
| 10 | Start the local results API |

Options run their prerequisites automatically (for example, 9 loads the
data and runs RFM, clustering and text profiles if needed).

### Non-interactive run

```powershell
.\.venv\Scripts\python.exe main.py --batch
```

Loads the data, runs RFM, exports the results and prints the segment summary.

### Local results API (read-only)

```powershell
.\.venv\Scripts\python.exe main.py --batch      # export results first
.\.venv\Scripts\python.exe -m src.api
```

Then open `http://127.0.0.1:5000/summary`. Endpoints: `/health`,
`/summary`, `/segments`, `/segments/<name>/customers`, `/customers/<id>`.
The API only listens on this computer. If Flask is unavailable, the menu
(options 3–6) shows the same results.

### Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -q                         # all tests (~1 minute)
.\.venv\Scripts\python.exe -m pytest -q -m "not integration"    # fast unit tests only
```

### Notebooks

| Notebook | Content |
|---|---|
| 01_data_exploration | Exploring customers, orders, items and products |
| 02_data_quality | Cleaning and validation steps |
| 03_rfm_analysis | RFM metrics, scores and segments |
| 04_clustering_and_report | Model comparison, clusters and the report |
| 05_product_text_analysis | Text preprocessing, Bag-of-Words, TF-IDF, n-grams, segment profiles |

Notebooks are committed without outputs; run them after generating the dataset.

## Outputs

Written to `outputs/` (excluded from Git):

- `outputs/rfm/` — customer RFM scores and segments, segment summary
- `outputs/clustering/` — model comparison, cluster assignments and profiles
- `outputs/nlp/` — top and distinctive product terms per segment, category mix
- `outputs/report/` — seven charts, CSV tables and `report_summary.txt`

## RFM Business Rules

- Snapshot date: October 1, 2026
- Qualifying orders: Delivered only
- Returned and Cancelled orders are excluded
- Frequency counts distinct qualifying order IDs
- Monetary uses subtotal minus recorded discount
- Shipping is excluded from Monetary
- Customers without a delivered order are labelled "No Qualifying Purchase"

Scores, segment rules and results: [docs/RFM_SPEC.md](docs/RFM_SPEC.md).

## Project Structure

```
main.py                 entry point (menu, --batch)
config/settings.json    snapshot date, paths, scoring and clustering settings
scripts/                dataset generator
src/                    data loading and cleaning, RFM, clustering, NLP, report, CLI, API
tests/                  unit and integration tests
notebooks/              walkthrough notebooks 01-05
docs/                   proposal and project documentation
```

## Documentation

- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — modules, data flow and design decisions
- [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md) — every column and known data issues
- [docs/RFM_SPEC.md](docs/RFM_SPEC.md) — RFM scoring and segment rules
- [docs/RESULTS.md](docs/RESULTS.md) — clustering, report and NLP results
- [docs/PROGRESS.md](docs/PROGRESS.md) — project status
- [CONTRIBUTING.md](CONTRIBUTING.md) — rules for working on the project

The dataset is synthetic and for academic use only; it must not be
committed or redistributed.
