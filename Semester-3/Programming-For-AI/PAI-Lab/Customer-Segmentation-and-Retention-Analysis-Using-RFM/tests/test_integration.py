"""End-to-end integration tests on the real generated dataset.

Runs Affan's generator (scripts/make_rich_dataset.py, fixed seed) into a
temporary folder, then: Phase 1 -> RFM -> export -> CLI batch -> API.
Also checks the hand-off contracts that clustering (Rafay) and the NLP
profiler (Affan) will consume. Takes ~10 s; skip with `-m "not integration"`.
"""
import json
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from src import api, cli
from src.config import PROJECT_ROOT, load_settings
from src.data_ingestion import load_project_data
from src.data_validation import prepare_rfm_orders
from src.rfm_analysis import NO_PURCHASE, OUTPUT_COLUMNS, SEGMENT_ORDER

pytestmark = pytest.mark.integration

GENERATOR = PROJECT_ROOT / "scripts" / "make_rich_dataset.py"

# Regression values for the seeded generator (docs/RFM_SPEC.md §4).
EXPECTED_SEGMENTS = {
    "Champions": 364, "Loyal": 144, "New": 246, "At Risk": 185,
    "Inactive": 495, "Needs Attention": 266, NO_PURCHASE: 100,
}
EXPECTED_REVENUE = 1109435.92


@pytest.fixture(scope="session")
def generated(tmp_path_factory):
    """Generate the dataset once; return (settings_path, settings)."""
    root = tmp_path_factory.mktemp("generated")
    result = subprocess.run([sys.executable, "-W", "ignore", str(GENERATOR)],
                            cwd=root, capture_output=True, text=True, timeout=600)
    assert result.returncode == 0, result.stderr

    settings = json.loads((PROJECT_ROOT / "config" / "settings.json").read_text(encoding="utf-8"))
    settings["paths"] = {"raw_data": str(root / "data" / "raw"),
                         "rfm_output": str(root / "outputs" / "rfm")}
    settings_path = root / "settings.json"
    settings_path.write_text(json.dumps(settings), encoding="utf-8")
    return settings_path, load_settings(settings_path)


@pytest.fixture(scope="session")
def batch_outputs(generated):
    settings_path, settings = generated
    assert cli.main(["--settings", str(settings_path), "--batch"]) == 0
    out = settings["paths"]["rfm_output"]
    customers = pd.read_csv(out / "customer_rfm.csv", dtype={"rfm_code": str})
    summary = pd.read_csv(out / "segment_summary.csv")
    return settings, customers, summary


# ------------------------------------------------------------ Phase 1 input

def test_generator_output_matches_documented_shapes(generated):
    _, settings = generated
    data = load_project_data(settings["paths"]["raw_data"])
    shapes = {name: table.shape for name, table in data.items()}
    assert shapes == {"customers": (1800, 10), "orders": (8786, 14),
                      "order_items": (18127, 5), "products": (38, 6)}


def test_phase1_contract(generated):
    _, settings = generated
    data = load_project_data(settings["paths"]["raw_data"])
    orders = prepare_rfm_orders(data["orders"], data["customers"])
    assert orders.shape == (7784, 4)
    assert list(orders.columns) == ["order_id", "customer_id", "order_datetime",
                                    "net_product_revenue"]
    assert pd.api.types.is_datetime64_any_dtype(orders["order_datetime"])


# ------------------------------------------------------ RFM through the CLI

def test_customer_rfm_contract(batch_outputs):
    _, customers, _ = batch_outputs
    assert list(customers.columns) == OUTPUT_COLUMNS
    assert len(customers) == 1800 and customers["customer_id"].is_unique
    assert set(customers["segment"]) <= set(SEGMENT_ORDER)

    buyers = customers[customers["frequency"] > 0]
    for column in ("r_score", "f_score", "m_score"):
        assert buyers[column].between(1, 5).all()
    assert (buyers["rfm_total"] == buyers[["r_score", "f_score", "m_score"]].sum(axis=1)).all()

    no_buy = customers[customers["segment"] == NO_PURCHASE]
    assert (no_buy["frequency"] == 0).all() and no_buy["r_score"].isna().all()


def test_segment_counts_and_revenue_regression(batch_outputs):
    _, customers, summary = batch_outputs
    assert customers["segment"].value_counts().to_dict() == EXPECTED_SEGMENTS
    assert round(customers["monetary"].sum(), 2) == EXPECTED_REVENUE
    assert summary.set_index("segment")["customers"].to_dict() == EXPECTED_SEGMENTS
    assert summary["pct_revenue"].sum() == pytest.approx(100, abs=0.05)


def test_rfm_totals_reconcile_with_phase1(generated, batch_outputs):
    _, settings = generated
    _, customers, _ = batch_outputs
    data = load_project_data(settings["paths"]["raw_data"])
    orders = prepare_rfm_orders(data["orders"], data["customers"])
    assert customers["frequency"].sum() == len(orders)
    per_customer = orders.groupby("customer_id")["net_product_revenue"].sum().round(2)
    merged = customers.set_index("customer_id")["monetary"].reindex(per_customer.index)
    assert np.allclose(merged, per_customer)


# --------------------------------------------------------------- API layer

def test_api_serves_the_same_results(batch_outputs):
    settings, customers, _ = batch_outputs
    client = api.create_app(settings["paths"]["rfm_output"]).test_client()

    summary = client.get("/summary").get_json()
    assert summary["total_customers"] == 1800
    assert summary["total_revenue"] == EXPECTED_REVENUE
    assert {row["segment"]: row["customers"] for row in summary["segments"]} == EXPECTED_SEGMENTS

    sample = customers.sample(5, random_state=42)
    for _, row in sample.iterrows():
        body = client.get(f"/customers/{row['customer_id']}").get_json()
        assert body["segment"] == row["segment"]
        assert body["monetary"] == pytest.approx(row["monetary"])

    at_risk = client.get("/segments/at-risk/customers?limit=500").get_json()
    assert at_risk["total"] == EXPECTED_SEGMENTS["At Risk"]


# ------------------------------------------- hand-off to teammates' modules

def test_clustering_input_is_ready(batch_outputs):
    """Rafay: log1p + scale of R/F/M for purchasing customers must be finite."""
    _, customers, _ = batch_outputs
    buyers = customers[customers["frequency"] > 0]
    features = np.log1p(buyers[["recency_days", "frequency", "monetary"]].to_numpy(dtype=float))
    assert features.shape == (1700, 3)
    assert np.isfinite(features).all()
    assert (features.std(axis=0) > 0).all()


def test_nlp_input_join_is_complete(generated, batch_outputs):
    """Affan: every delivered order joins to items, product names and a segment."""
    _, settings = generated
    _, customers, _ = batch_outputs
    data = load_project_data(settings["paths"]["raw_data"])
    orders = prepare_rfm_orders(data["orders"], data["customers"])

    joined = (data["order_items"]
              .merge(orders[["order_id", "customer_id"]], on="order_id", how="inner")
              .merge(data["products"][["product_id", "product_name"]], on="product_id",
                     how="left", validate="many_to_one")
              .merge(customers[["customer_id", "segment"]], on="customer_id",
                     how="left", validate="many_to_one"))

    assert joined["order_id"].nunique() == len(orders)
    assert joined["product_name"].notna().all()
    assert joined["segment"].notna().all()
    purchasing_segments = set(SEGMENT_ORDER) - {NO_PURCHASE}
    assert set(joined["segment"]) == purchasing_segments
