"""End-to-end clustering + report on the real generated dataset.

Reuses the session fixtures from tests/test_integration.py (generator ->
Phase 1 -> RFM via the CLI batch run). Regression values are documented in
docs/RESULTS.md.
"""
import pytest

from src.clustering import KMeansSegmenter, run_clustering
from src.data_ingestion import load_project_data
from src.data_validation import prepare_rfm_orders
from src.reporting import ReportBuilder
from tests.test_integration import batch_outputs, generated  # noqa: F401  (fixtures)

pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def real_clustering(batch_outputs):  # noqa: F811
    settings, customers, _ = batch_outputs
    return run_clustering(customers, settings)


def test_selected_model_regression(real_clustering):
    result = real_clustering
    assert (result.best_model, result.best_k) == (KMeansSegmenter.name, 4)
    assert result.best_is_stable
    assert len(result.comparison) == 12                      # 2 models x k = 3..8
    best = result.comparison.loc[(result.comparison["model"] == result.best_model)
                                 & (result.comparison["k"] == result.best_k)].iloc[0]
    assert best["silhouette"] == pytest.approx(0.3945, abs=1e-3)
    assert best["stability_ari"] >= 0.8


def test_clusters_line_up_with_rfm_segments(real_clustering):
    profiles = real_clustering.profiles.set_index("cluster")
    assert profiles["customers"].sum() == 1700
    assert profiles.loc[0, "dominant_segment"] == "Champions"     # highest-value cluster
    assert profiles.loc[0, "pct_revenue"] > 50
    assert set(profiles["dominant_segment"]) >= {"Champions", "Inactive", "New"}
    assert real_clustering.agreement["nmi"] > 0.5


def test_full_report_on_real_data(generated, batch_outputs, real_clustering, tmp_path):  # noqa: F811
    _, settings = generated
    _, customers, summary = batch_outputs
    data = load_project_data(settings["paths"]["raw_data"])
    orders = prepare_rfm_orders(data["orders"], data["customers"])

    written = ReportBuilder(customers, summary, orders, tmp_path / "report",
                            clustering=real_clustering).build()
    assert len([n for n in written if n.endswith(".png")]) == 6
    text = written["report_summary.txt"].read_text(encoding="utf-8")
    assert "Customers: 1,800 (1,700 with a delivered purchase)" in text
    assert "Net product revenue: 1,109,435.92" in text
    assert "Best model: K-Means with k=4" in text
