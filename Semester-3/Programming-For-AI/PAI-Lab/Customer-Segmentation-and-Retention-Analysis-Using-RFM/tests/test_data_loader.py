"""Data-quality tests for src/data_loader.py, on the tiny_project fixture (conftest.py).

tiny_project: 3 customers (C3 city "DUBAI ", C2 no gender, C3 no age),
6 order rows with 1 exact duplicate, 3 delivered orders (ORD-1, ORD-2, ORD-3),
5 order lines, 2 products.
"""
import pandas as pd
import pytest

from src.config import load_settings
from src.data_ingestion import load_project_data
from src.data_loader import DataLoader
from src.data_validation import prepare_rfm_orders


@pytest.fixture
def raw_folder(tiny_project):
    return load_settings(tiny_project)["paths"]["raw_data"]


def rewrite(folder, name, change):
    path = folder / f"{name}.csv"
    change(pd.read_csv(path)).to_csv(path, index=False)


def test_run_produces_every_table(raw_folder):
    loader = DataLoader(raw_folder).run()
    assert loader.report["rows"] == {"customers": 3, "orders": 6, "order_items": 5, "products": 2}
    assert loader.report["duplicate_order_rows_removed"] == 1
    assert loader.report["orders_with_subtotal_mismatch"] == 0
    assert loader.report["delivered_orders"] == 3
    assert loader.report["delivered_order_lines"] == 3      # ORD-4/5 lines are not delivered
    assert len(loader.orders) == 5


def test_rfm_orders_match_phase1_exactly(raw_folder):
    loader = DataLoader(raw_folder).run()
    data = load_project_data(raw_folder)
    pd.testing.assert_frame_equal(loader.rfm_orders,
                                  prepare_rfm_orders(data["orders"], data["customers"]))


def test_customers_are_cleaned(raw_folder):
    loader = DataLoader(raw_folder).run()
    customers = loader.customers.set_index("customer_id")
    assert customers.loc["C3", "city"] == "Dubai"
    assert customers.loc["C2", "gender"] == "Unknown"
    assert bool(customers.loc["C3", "age_was_missing"])
    assert loader.tables["customers"].loc[2, "city"] == "DUBAI "     # raw table untouched


def test_transactions_join(raw_folder):
    tx = DataLoader(raw_folder).run().transactions
    assert set(tx["order_id"]) == {"ORD-1", "ORD-2", "ORD-3"}
    assert {"customer_id", "product_name", "category", "quantity"} <= set(tx.columns)
    assert tx["product_name"].notna().all()


def test_missing_folder(tmp_path):
    with pytest.raises(FileNotFoundError, match="Raw data folder not found"):
        DataLoader(tmp_path / "nowhere").load()


def test_missing_file(raw_folder):
    (raw_folder / "products.csv").unlink()
    with pytest.raises(FileNotFoundError, match="products.csv"):
        DataLoader(raw_folder).load()


@pytest.mark.parametrize("table, change, message", [
    ("orders", lambda df: df.drop(columns="order_status"), "orders.csv is missing columns"),
    ("products", lambda df: pd.concat([df, df.iloc[[0]]]), "duplicate product_id"),
    ("customers", lambda df: pd.concat([df, df.iloc[[0]]]), "duplicate customer_id"),
    ("order_items", lambda df: df.assign(product_id="P999"), "unknown product"),
    ("order_items", lambda df: df.assign(order_id="ORD-999"), "unknown order"),
    ("order_items", lambda df: df.assign(quantity=0), "non-positive quantities"),
    ("order_items", lambda df: df.assign(line_no=1, order_id="ORD-1"), "duplicate order lines"),
    ("orders", lambda df: df.assign(customer_id="C999"), "unknown customer"),
])
def test_validation_failures(raw_folder, table, change, message):
    rewrite(raw_folder, table, change)
    loader = DataLoader(raw_folder).load()
    with pytest.raises(ValueError, match=message):
        loader.validate()


def test_conflicting_duplicate_order_ids_rejected(raw_folder):
    # Same order_id twice with different content is not a safe duplicate to drop.
    rewrite(raw_folder, "orders",
            lambda df: pd.concat([df, df.iloc[[0]].assign(subtotal=999.0)]))
    with pytest.raises(ValueError, match="Duplicate order IDs"):
        DataLoader(raw_folder).load().validate()


def test_subtotal_mismatch_is_reported(raw_folder):
    rewrite(raw_folder, "order_items", lambda df: df.assign(unit_price=df["unit_price"] + 1))
    loader = DataLoader(raw_folder).load().validate()
    assert loader.report["orders_with_subtotal_mismatch"] == 5


def test_steps_must_run_in_order(raw_folder):
    loader = DataLoader(raw_folder)
    with pytest.raises(RuntimeError, match="load"):
        loader.validate()
    with pytest.raises(RuntimeError, match="clean"):
        loader.load().join()
