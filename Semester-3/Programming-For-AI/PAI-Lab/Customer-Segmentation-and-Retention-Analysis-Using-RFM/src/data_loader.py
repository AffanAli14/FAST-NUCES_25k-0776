"""DataLoader (proposal §3.1): load(), validate(), clean(), join().

Wraps the Phase 1 functions in src/data_ingestion.py and
src/data_validation.py (unchanged) plus src/customer_cleaning.py, and adds
schema and referential-integrity checks for all four raw tables.

    loader = DataLoader("data/raw").run()
    loader.rfm_orders        # delivered orders for RFM (Phase 1 contract)
    loader.customers         # cleaned customers
    loader.transactions      # delivered order lines joined with products
"""
from pathlib import Path

import pandas as pd

from src.customer_cleaning import clean_customers, cleaning_report
from src.data_ingestion import load_project_data
from src.data_validation import clean_order_headers, prepare_rfm_orders, validate_order_headers

TABLE_FILES = ["customers", "orders", "order_items", "products"]
REQUIRED_COLUMNS = {
    "customers": ["customer_id", "gender", "age", "age_group", "city", "country",
                  "acquisition_channel", "signup_date"],
    "orders": ["order_id", "customer_id", "order_datetime", "payment_method", "subtotal",
               "discount_amount", "shipping_fee", "order_total", "order_status"],
    "order_items": ["order_id", "line_no", "product_id", "quantity", "unit_price"],
    "products": ["product_id", "product_name", "category", "brand", "list_price"],
}


class DataLoader:
    """Loads, validates, cleans and joins the Hearth & Co. raw tables."""

    def __init__(self, data_folder, snapshot_date="2026-10-01"):
        self.data_folder = Path(data_folder)
        self.snapshot_date = snapshot_date
        self.tables = None              # raw tables, as read from disk
        self.report = {}                # what validate() and clean() found
        self.customers = None           # cleaned customers
        self.orders = None              # cleaned order headers (all statuses)
        self.rfm_orders = None          # delivered orders for RFM
        self.transactions = None        # delivered order lines + products

    # ---------------------------------------------------------------- load

    def load(self):
        if not self.data_folder.is_dir():
            raise FileNotFoundError(
                f"Raw data folder not found: {self.data_folder} "
                "(run scripts/make_rich_dataset.py from the project root first)")
        missing = [f"{name}.csv" for name in TABLE_FILES
                   if not (self.data_folder / f"{name}.csv").is_file()]
        if missing:
            raise FileNotFoundError(f"Missing data files in {self.data_folder}: {missing}")
        self.tables = load_project_data(self.data_folder)
        return self

    # ------------------------------------------------------------ validate

    def validate(self):
        """Check schemas and keys; raise ValueError on any hard problem."""
        self._require("tables", "load")
        tables = self.tables
        for name, columns in REQUIRED_COLUMNS.items():
            absent = [c for c in columns if c not in tables[name].columns]
            if absent:
                raise ValueError(f"{name}.csv is missing columns: {absent}")

        customers, products, items = tables["customers"], tables["products"], tables["order_items"]
        for name, table, key in (("customers", customers, "customer_id"),
                                 ("products", products, "product_id")):
            if table[key].isna().any() or table[key].duplicated().any():
                raise ValueError(f"{name}.csv has missing or duplicate {key} values")

        cleaned_orders = clean_order_headers(tables["orders"])
        validate_order_headers(cleaned_orders)          # Phase 1 check (raises)

        checks = {
            "orders with unknown customer": ~cleaned_orders["customer_id"].isin(customers["customer_id"]),
            "order lines with unknown order": ~items["order_id"].isin(cleaned_orders["order_id"]),
            "order lines with unknown product": ~items["product_id"].isin(products["product_id"]),
            "duplicate order lines": items.duplicated(["order_id", "line_no"]),
            "non-positive quantities": items["quantity"] <= 0,
        }
        problems = {name: int(mask.sum()) for name, mask in checks.items() if mask.any()}
        if problems:
            raise ValueError(f"Data integrity problems: {problems}")

        line_totals = (items["quantity"] * items["unit_price"]).groupby(items["order_id"]).sum()
        subtotal_gap = (cleaned_orders.set_index("order_id")["subtotal"]
                        - line_totals.reindex(cleaned_orders["order_id"]).to_numpy()).abs()
        self.report.update({
            "rows": {name: len(table) for name, table in tables.items()},
            "duplicate_order_rows_removed": len(tables["orders"]) - len(cleaned_orders),
            "orders_with_subtotal_mismatch": int((subtotal_gap > 0.01).sum()),
        })
        return self

    # --------------------------------------------------------------- clean

    def clean(self):
        self._require("tables", "load")
        raw_customers = self.tables["customers"]
        self.customers = clean_customers(raw_customers)
        self.orders = clean_order_headers(self.tables["orders"])
        self.rfm_orders = prepare_rfm_orders(self.tables["orders"], raw_customers,
                                             snapshot_date=self.snapshot_date)
        self.report["customer_cleaning"] = cleaning_report(raw_customers, self.customers)
        self.report["delivered_orders"] = len(self.rfm_orders)
        return self

    # ---------------------------------------------------------------- join

    def join(self):
        """Delivered order lines with product details and customer IDs."""
        self._require("rfm_orders", "clean")
        lines = self.tables["order_items"].merge(
            self.rfm_orders[["order_id", "customer_id", "order_datetime"]],
            on="order_id", how="inner", validate="many_to_one")
        self.transactions = lines.merge(
            self.tables["products"][["product_id", "product_name", "category", "brand"]],
            on="product_id", how="left", validate="many_to_one")
        if self.transactions["product_name"].isna().any():
            raise ValueError("Order lines reference unknown products")
        self.report["delivered_order_lines"] = len(self.transactions)
        return self

    def run(self):
        """load() -> validate() -> clean() -> join()."""
        return self.load().validate().clean().join()

    def _require(self, attribute, step):
        if getattr(self, attribute) is None:
            raise RuntimeError(f"DataLoader: call {step}() first")
