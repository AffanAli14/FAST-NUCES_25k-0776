# Customer Segmentation and Retention Analysis Using RFM 

A python-based customer analytics project using RFM analysis,
machine learning clustering, and NLP for customer segmentation.


## Project Setup

This project analyzes synthetic Hearth & Co. customer
transactions using Python, Pandas, NumPy, Machine
Learning, and visualization.

### Requirements

- Python 3.12
- Git
- Visual Studio Code (recommended)

### 1. Clone the Repository

git clone --branch feature/affan-data-ingestion https://github.com/AffanAli14/FAST-NUCES_25k-0776.git

Navigate to:

Semester-3/Programming-For-AI/PAI-Lab/Customer-Segmentation-and-Retention-Analysis-Using-RFM

### 2. Create a Virtual Environment

Run from the Customer Segmentation project folder:

py -3.12 -m venv .venv

### 3. Install Dependencies

.\.venv\Scripts\python.exe -m pip install -r requirements.txt

### 4. Generate the Dataset

.\.venv\Scripts\python.exe scripts\make_rich_dataset.py

The generator creates:
- data/raw/customers.csv
- data/raw/orders.csv
- data/raw/order_items.csv
- data/raw/products.csv
- data/processed/hearth_co_sales_flat.csv

The generated datasets are synthetic and excluded
from Git. Do not rerun the generator while its
output files already exist.

### 5. Verify the RFM Input

Run from the project root:

.\.venv\Scripts\python.exe -c "from src.data_ingestion import load_project_data; from src.data_validation import prepare_rfm_orders; d = load_project_data('data/raw'); r = prepare_rfm_orders(d['orders'], d['customers']); print(r.shape)"

Expected output:

(7784, 4)

### RFM Business Rules

- Snapshot date: October 1, 2026
- Qualifying orders: Delivered only
- Returned and Cancelled orders are excluded
- Frequency counts distinct qualifying order IDs
- Monetary uses subtotal minus recorded discount
- Shipping is excluded from Monetary