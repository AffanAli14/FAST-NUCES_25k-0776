"""Synthetic RFM data with known structure, for clustering and reporting tests."""
import numpy as np
import pandas as pd

from src.rfm_analysis import RFMAnalyzer

# (name, customers, recency range in days, orders range, revenue per order range)
GROUPS = [
    ("best", 40, (5, 30), (10, 15), (120, 180)),       # recent, frequent, high spend
    ("lapsed", 40, (300, 400), (1, 1), (40, 90)),      # long gone, one order
    ("fresh", 40, (10, 40), (1, 1), (40, 90)),         # recent, one order
]
SNAPSHOT = pd.Timestamp("2026-10-01")


def synthetic_orders(seed=0):
    """Delivered orders (Phase 1 shape) + customers, with 3 clear groups and 5 non-buyers."""
    rng = np.random.default_rng(seed)
    rows, ids, truth = [], [], {}
    number = 0
    for name, count, recency, orders, value in GROUPS:
        for _ in range(count):
            cid = f"C{len(ids) + 1:04d}"
            ids.append(cid)
            truth[cid] = name
            last = SNAPSHOT - pd.Timedelta(days=int(rng.integers(*recency, endpoint=True)))
            for k in range(int(rng.integers(*orders, endpoint=True))):
                number += 1
                when = last - pd.Timedelta(days=int(20 * k))
                rows.append((f"O{number:05d}", cid, when, round(float(rng.uniform(*value)), 2)))
    for _ in range(5):
        ids.append(f"C{len(ids) + 1:04d}")
    orders = pd.DataFrame(rows, columns=["order_id", "customer_id", "order_datetime",
                                         "net_product_revenue"])
    return orders, pd.DataFrame({"customer_id": ids}), truth


def synthetic_analysis(seed=0):
    """Return (analyzer, customer_rfm, rfm_orders, truth) for the synthetic data."""
    orders, customers, truth = synthetic_orders(seed)
    analyzer = RFMAnalyzer()
    customer_rfm = analyzer.run(orders, customers)
    return analyzer, customer_rfm, orders, truth
