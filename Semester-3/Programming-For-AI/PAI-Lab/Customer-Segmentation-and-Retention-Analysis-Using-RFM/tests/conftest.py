"""Shared fixtures: small hand-built datasets with known answers.

None of the tests need the real (generated) dataset.
"""
import json

import pandas as pd
import pytest

SNAPSHOT = "2026-10-01"


def make_orders(rows):
    """rows: (order_id, customer_id, 'YYYY-MM-DD HH:MM', revenue) -> RFM orders frame."""
    frame = pd.DataFrame(rows, columns=["order_id", "customer_id", "order_datetime",
                                        "net_product_revenue"])
    frame["order_datetime"] = pd.to_datetime(frame["order_datetime"])
    return frame


def make_customers(ids):
    return pd.DataFrame({"customer_id": list(ids)})


@pytest.fixture
def small_orders():
    """Three buyers and one non-buyer (C4) with hand-checked R/F/M values.

    C1: 3 orders, last 2026-09-30 23:59 -> R=1,   F=3, M=60.00
    C2: 1 order,  last 2026-06-03       -> R=120, F=1, M=10.50
    C3: 2 orders, last 2026-01-01       -> R=273, F=2, M=200.25
    C4: no orders                       -> no-purchase
    """
    orders = make_orders([
        ("O1", "C1", "2026-01-10 09:00", 10.00),
        ("O2", "C1", "2026-05-01 12:30", 20.00),
        ("O3", "C1", "2026-09-30 23:59", 30.00),
        ("O4", "C2", "2026-06-03 08:15", 10.50),
        ("O5", "C3", "2025-12-01 10:00", 100.10),
        ("O6", "C3", "2026-01-01 00:01", 100.15),
    ])
    return orders, make_customers(["C1", "C2", "C3", "C4"])


@pytest.fixture
def tiny_project(tmp_path):
    """A complete raw-data folder + settings.json, as the CLI and API expect.

    Exercises the Phase 1 cleaning too: one exact duplicate order row,
    a lower-case payment method, and cancelled/returned orders.
    Delivered result: C1 2 orders (70.00 + 45.00), C2 1 order (18.00),
    C3 none (only cancelled/returned).
    """
    raw = tmp_path / "data" / "raw"
    raw.mkdir(parents=True)

    pd.DataFrame({
        "customer_id": ["C1", "C2", "C3"],
        "customer_name": ["A B", "C D", "E F"],
        "gender": ["Female", None, "Male"],
        "age": [30, 41, None],
        "age_group": ["25-34", "35-44", None],
        "city": ["London", "Berlin", "DUBAI "],
        "country": ["UK", "Germany", "UAE"],
        "acquisition_channel": ["Referral", "TikTok", "Instagram"],
        "signup_date": ["2025-01-01", "2025-02-01", "2025-03-01"],
        "newsletter_opt_in": [True, False, True],
    }).to_csv(raw / "customers.csv", index=False)

    orders = pd.DataFrame([
        ["ORD-1", "C1", "2026-09-20 10:00", "Desktop", "Credit Card", None, 0, 70.0, 0.0, 0.0, 70.0, "Delivered", 3, 5],
        ["ORD-2", "C1", "2026-03-01 18:00", "Mobile App", "paypal", "WELCOME10", 10, 50.0, 5.0, 6.99, 51.99, "Delivered", 4, None],
        ["ORD-3", "C2", "2025-11-29 09:00", "Mobile Web", "Debit Card", None, 0, 18.0, 0.0, 6.99, 24.99, "Delivered", 5, 4],
        ["ORD-3", "C2", "2025-11-29 09:00", "Mobile Web", "Debit Card", None, 0, 18.0, 0.0, 6.99, 24.99, "Delivered", 5, 4],
        ["ORD-4", "C3", "2026-08-01 12:00", "Desktop", "Apple Pay", None, 0, 40.0, 0.0, 12.99, 52.99, "Cancelled", None, None],
        ["ORD-5", "C3", "2026-08-05 12:00", "Desktop", "Apple Pay", None, 0, 30.0, 0.0, 12.99, 42.99, "Returned", 6, 2],
    ], columns=["order_id", "customer_id", "order_datetime", "device", "payment_method",
                "coupon_code", "discount_pct", "subtotal", "discount_amount", "shipping_fee",
                "order_total", "order_status", "delivery_days", "customer_rating"])
    orders.to_csv(raw / "orders.csv", index=False)

    pd.DataFrame({
        "order_id": ["ORD-1", "ORD-2", "ORD-3", "ORD-4", "ORD-5"],
        "line_no": [1, 1, 1, 1, 1],
        "product_id": ["P001", "P002", "P001", "P002", "P001"],
        "quantity": [1, 2, 2, 1, 3],
        "unit_price": [70.0, 25.0, 9.0, 40.0, 10.0],
    }).to_csv(raw / "order_items.csv", index=False)

    pd.DataFrame({
        "product_id": ["P001", "P002"],
        "product_name": ["Ceramic Coffee Mug", "French Press"],
        "category": ["Kitchen", "Kitchen"],
        "brand": ["Lumen", "Nordvik"],
        "list_price": [9.0, 26.0],
        "unit_cost": [4.0, 12.0],
    }).to_csv(raw / "products.csv", index=False)

    settings = {
        "snapshot_date": SNAPSHOT,
        "random_state": 42,
        "paths": {"raw_data": str(raw), "rfm_output": str(tmp_path / "outputs" / "rfm")},
        "rfm": {"score_groups": 5, "frequency_bins": [1, 2, 3, 5, 9]},
    }
    settings_path = tmp_path / "settings.json"
    settings_path.write_text(json.dumps(settings), encoding="utf-8")
    return settings_path
