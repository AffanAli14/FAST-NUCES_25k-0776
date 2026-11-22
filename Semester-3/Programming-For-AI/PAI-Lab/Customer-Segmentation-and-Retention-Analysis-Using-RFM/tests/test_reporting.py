"""Tests for src/reporting.py (owner: Abdur Rafay Ahmed)."""
import types

import pandas as pd
import pytest

from src import reporting
from src.clustering import run_clustering
from src.reporting import ReportBuilder, monthly_revenue
from src.text_profiler import profile_segments
from tests.helpers_synthetic import synthetic_analysis

PRODUCTS = [("Yoga Mat", "Fitness"), ("Silk Pillowcase", "Bedding"), ("Ceramic Coffee Mug", "Kitchen")]


def synthetic_transactions(orders):
    """One order line per synthetic order; product depends on the customer number."""
    picks = [PRODUCTS[int(cid[1:]) % 3] for cid in orders["customer_id"]]
    return orders[["order_id", "customer_id"]].assign(
        product_name=[p[0] for p in picks], category=[p[1] for p in picks], quantity=1)

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
SETTINGS = {"random_state": 42, "clustering": {"k_range": [2, 4], "stability_runs": 3}}


@pytest.fixture(scope="module")
def analysis():
    analyzer, customer_rfm, orders, _ = synthetic_analysis()
    return analyzer, customer_rfm, orders, run_clustering(customer_rfm, SETTINGS)


@pytest.fixture(scope="module")
def text_profile(analysis):
    _, customer_rfm, orders, _ = analysis
    return profile_segments(synthetic_transactions(orders), customer_rfm)


def builder(analysis, folder, with_clustering=True, text_profile=None):
    analyzer, customer_rfm, orders, result = analysis
    return ReportBuilder(customer_rfm, analyzer.summary(), orders, folder,
                         clustering=result if with_clustering else None,
                         text_profile=text_profile)


def test_monthly_revenue_by_hand():
    orders = pd.DataFrame({
        "order_id": ["A", "B", "C"],
        "customer_id": ["C1", "C1", "C2"],
        "order_datetime": pd.to_datetime(["2026-01-05 09:00", "2026-01-30 23:00", "2026-02-01 00:30"]),
        "net_product_revenue": [10.0, 5.5, 2.25],
    })
    table = monthly_revenue(orders)
    assert table.to_dict("records") == [
        {"month": "2026-01", "orders": 2, "revenue": 15.5},
        {"month": "2026-02", "orders": 1, "revenue": 2.25},
    ]


def test_plot_writes_every_chart(analysis, tmp_path):
    paths = builder(analysis, tmp_path).plot()
    assert set(paths) == {"segment_overview", "rfm_distributions", "spending_by_segment",
                          "monthly_revenue", "cluster_comparison", "segment_vs_cluster"}
    for path in paths.values():
        assert path.read_bytes()[:8] == PNG_SIGNATURE
        assert path.stat().st_size > 10_000


def test_plot_without_clustering_skips_cluster_charts(analysis, tmp_path):
    paths = builder(analysis, tmp_path, with_clustering=False).plot()
    assert "cluster_comparison" not in paths and len(paths) == 4


def test_export_csv(analysis, tmp_path):
    paths = builder(analysis, tmp_path).export_csv()
    assert set(paths) == {"segment_summary", "monthly_revenue", "cluster_profiles",
                          "model_comparison"}
    _, customer_rfm, _, _ = analysis
    months = pd.read_csv(paths["monthly_revenue"])
    assert months["revenue"].sum() == pytest.approx(customer_rfm["monetary"].sum())


def test_write_summary_contents(analysis, tmp_path):
    _, customer_rfm, orders, result = analysis
    text = builder(analysis, tmp_path).write_summary().read_text(encoding="utf-8")
    assert f"Customers: {len(customer_rfm):,}" in text
    assert f"Delivered orders: {len(orders):,}" in text
    assert "KEY FINDINGS" in text and "SUGGESTED ACTIONS" in text
    assert f"k={result.best_k}" in text
    assert "do not demonstrate any real-world" in text


def test_build_returns_every_file(analysis, tmp_path):
    written = builder(analysis, tmp_path).build()
    assert len(written) == 6 + 4 + 1                    # charts + CSVs + summary
    assert {"monthly_revenue.png", "monthly_revenue.csv"} <= set(written)
    assert all(path.exists() for path in written.values())


def test_missing_columns_raise(analysis, tmp_path):
    analyzer, customer_rfm, orders, _ = analysis
    with pytest.raises(ValueError, match="segment"):
        ReportBuilder(customer_rfm.drop(columns="segment"), analyzer.summary(), orders, tmp_path)


def test_text_profile_adds_chart_tables_and_summary(analysis, text_profile, tmp_path):
    written = builder(analysis, tmp_path, text_profile=text_profile).build()
    assert {"segment_category_mix.png", "segment_category_mix.csv",
            "segment_distinctive_terms.csv"} <= set(written)
    assert written["segment_category_mix.png"].read_bytes()[:8] == PNG_SIGNATURE
    text = written["report_summary.txt"].read_text(encoding="utf-8")
    assert "PRODUCT INTERESTS" in text
    assert "than other customers; top category" in text


def test_report_without_text_profile_is_unchanged(analysis, tmp_path):
    written = builder(analysis, tmp_path).build()
    assert not any("category_mix" in name for name in written)
    assert "PRODUCT INTERESTS" not in written["report_summary.txt"].read_text(encoding="utf-8")


def test_run_from_cli_runs_clustering_when_needed(analysis, tmp_path):
    analyzer, customer_rfm, orders, _ = analysis
    printed = []
    context = types.SimpleNamespace(
        loader=types.SimpleNamespace(transactions=synthetic_transactions(orders)),
        customer_rfm=customer_rfm, analyzer=analyzer, rfm_orders=orders,
        settings={**SETTINGS, "snapshot_date": "2026-10-01",
                  "paths": {"rfm_output": tmp_path / "outputs" / "rfm"}},
        output=printed.append)
    reporting.run_from_cli(context)
    assert "Running clustering for the report..." in printed
    assert "Building product-interest profiles for the report..." in printed
    assert context.clustering_result is not None and context.text_profile_result is not None
    assert (tmp_path / "outputs" / "report" / "report_summary.txt").is_file()

    printed.clear()
    reporting.run_from_cli(context)                    # second time reuses the result
    assert "Running clustering for the report..." not in printed
    assert "Building product-interest profiles for the report..." not in printed
