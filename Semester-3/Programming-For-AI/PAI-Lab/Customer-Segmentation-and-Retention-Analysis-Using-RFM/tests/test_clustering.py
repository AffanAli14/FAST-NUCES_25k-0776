"""Evaluation tests for src/clustering.py (owner: Abdur Rafay Ahmed)."""
import types

import numpy as np
import pandas as pd
import pytest
from sklearn.datasets import make_blobs
from sklearn.metrics import adjusted_rand_score

from src import clustering
from src.clustering import (
    AgglomerativeSegmenter, BaseSegmenter, KMeansSegmenter, SEGMENTERS,
    choose_best, compare_models, prepare_features, run_clustering, subsample_stability,
)
from tests.helpers_synthetic import synthetic_analysis
from tests.test_cli import run_menu


@pytest.fixture
def blobs():
    features, truth = make_blobs(n_samples=150, centers=3, n_features=3,
                                 cluster_std=0.4, random_state=7)
    return features, truth


@pytest.fixture(scope="module")
def synthetic():
    return synthetic_analysis()


# ------------------------------------------------------------ class design

def test_segmenters_share_the_base_interface():
    assert all(issubclass(cls, BaseSegmenter) for cls in SEGMENTERS)
    with pytest.raises(TypeError):
        BaseSegmenter(3)                       # abstract: cannot be instantiated


@pytest.mark.parametrize("segmenter_cls", SEGMENTERS)
def test_each_segmenter_recovers_well_separated_groups(segmenter_cls, blobs):
    features, truth = blobs
    segmenter = segmenter_cls(3, random_state=42)
    labels = segmenter.fit_predict(features)       # same call for every model (polymorphism)
    assert adjusted_rand_score(truth, labels) == pytest.approx(1.0)
    metrics = segmenter.evaluate(features)
    assert metrics["model"] == segmenter_cls.name and metrics["k"] == 3
    assert metrics["silhouette"] > 0.7
    assert metrics["smallest_cluster_pct"] == pytest.approx(100 / 3, abs=1)


def test_kmeans_is_reproducible(blobs):
    features, _ = blobs
    first = KMeansSegmenter(3, random_state=42).fit_predict(features)
    second = KMeansSegmenter(3, random_state=42).fit_predict(features)
    assert (first == second).all()


@pytest.mark.parametrize("segmenter_cls", SEGMENTERS)
def test_segmenter_input_errors(segmenter_cls, blobs):
    features, _ = blobs
    with pytest.raises(ValueError, match="at least 2"):
        segmenter_cls(1)
    with pytest.raises(ValueError, match="need at least 5 rows"):
        segmenter_cls(5).fit_predict(features[:4])
    with pytest.raises(RuntimeError, match="fit_predict"):
        segmenter_cls(3).evaluate(features)
    with pytest.raises(ValueError, match="at least 2 clusters"):
        segmenter_cls(3).evaluate(features, np.zeros(len(features), dtype=int))


# ------------------------------------------------------------- features

def test_prepare_features_uses_buyers_only_and_standardises(synthetic):
    _, customer_rfm, _, _ = synthetic
    buyers, features = prepare_features(customer_rfm)
    assert len(buyers) == 120 and (buyers["frequency"] > 0).all()     # 5 non-buyers dropped
    assert features.shape == (120, 3)
    assert np.allclose(features.mean(axis=0), 0, atol=1e-9)
    assert np.allclose(features.std(axis=0), 1)


def test_prepare_features_errors(synthetic):
    _, customer_rfm, _, _ = synthetic
    with pytest.raises(ValueError, match="missing columns"):
        prepare_features(customer_rfm.drop(columns="monetary"))
    with pytest.raises(ValueError, match="No purchasing customers"):
        prepare_features(customer_rfm.loc[customer_rfm["frequency"] == 0])


# ------------------------------------------------------ evaluation logic

def test_stability_is_high_for_clear_structure(blobs):
    features, _ = blobs
    for cls in SEGMENTERS:
        assert subsample_stability(cls, features, 3, runs=5) > 0.95


def test_compare_models_covers_every_model_and_k(blobs):
    features, _ = blobs
    table = compare_models(features, [2, 3, 4], stability_runs=3)
    assert len(table) == 6
    assert set(table["model"]) == {cls.name for cls in SEGMENTERS}
    assert {"silhouette", "davies_bouldin", "calinski_harabasz", "stability_ari"} <= set(table)
    best_k = table.loc[table["silhouette"].idxmax(), "k"]
    assert best_k == 3                                            # the true number of blobs


def test_choose_best_prefers_stable_configurations():
    table = pd.DataFrame([
        {"model": "Agglomerative (Ward)", "k": 3, "silhouette": 0.41, "stability_ari": 0.66},
        {"model": "K-Means", "k": 4, "silhouette": 0.39, "stability_ari": 0.98},
        {"model": "K-Means", "k": 3, "silhouette": 0.38, "stability_ari": 0.99},
    ])
    assert choose_best(table, 0.8) == ("K-Means", 4, True)


def test_choose_best_falls_back_when_nothing_is_stable():
    table = pd.DataFrame([
        {"model": "K-Means", "k": 3, "silhouette": 0.30, "stability_ari": 0.5},
        {"model": "Agglomerative (Ward)", "k": 3, "silhouette": 0.35, "stability_ari": 0.6},
    ])
    assert choose_best(table, 0.8) == ("Agglomerative (Ward)", 3, False)


def test_choose_best_breaks_ties_by_smaller_k_then_kmeans():
    table = pd.DataFrame([
        {"model": "Agglomerative (Ward)", "k": 3, "silhouette": 0.4, "stability_ari": 0.9},
        {"model": "K-Means", "k": 4, "silhouette": 0.4, "stability_ari": 0.9},
        {"model": "K-Means", "k": 3, "silhouette": 0.4, "stability_ari": 0.9},
    ])
    assert choose_best(table)[:2] == ("K-Means", 3)


# -------------------------------------------------------- full pipeline

@pytest.fixture(scope="module")
def result(synthetic):
    _, customer_rfm, _, _ = synthetic
    settings = {"random_state": 42,
                "clustering": {"k_range": [2, 5], "stability_runs": 5}}
    return run_clustering(customer_rfm, settings)


def test_run_clustering_finds_the_three_planted_groups(synthetic, result):
    _, _, _, truth = synthetic
    assert result.best_k == 3 and result.best_is_stable
    planted = result.assignments["customer_id"].map(truth)
    assert adjusted_rand_score(planted, result.assignments["best_cluster"]) == pytest.approx(1.0)


def test_clusters_are_numbered_by_value(result):
    spend = result.profiles.set_index("cluster")["mean_monetary"]
    assert list(spend.index) == sorted(spend.index)
    assert spend.is_monotonic_decreasing


def test_result_tables_are_consistent(result):
    assert result.profiles["customers"].sum() == 120
    assert result.profiles["pct_revenue"].sum() == pytest.approx(100, abs=0.05)
    assert result.crosstab.to_numpy().sum() == 120
    assert {"kmeans_cluster", "agglomerative_cluster", "best_cluster", "segment"} <= set(
        result.assignments.columns)
    assert 0 <= result.agreement["nmi"] <= 1
    assert len(result.summary_lines()) == 3


def test_run_clustering_is_reproducible(synthetic, result):
    _, customer_rfm, _, _ = synthetic
    again = run_clustering(customer_rfm, {"random_state": 42,
                                          "clustering": {"k_range": [2, 5], "stability_runs": 5}})
    pd.testing.assert_frame_equal(result.comparison, again.comparison)
    pd.testing.assert_frame_equal(result.assignments, again.assignments)


@pytest.mark.parametrize("k_range", [[1, 4], [5, 3]])
def test_invalid_k_range(synthetic, k_range):
    _, customer_rfm, _, _ = synthetic
    with pytest.raises(ValueError, match="k_range"):
        run_clustering(customer_rfm, {"clustering": {"k_range": k_range}})


def test_export_writes_all_tables(result, tmp_path):
    paths = clustering.export(result, tmp_path / "clustering")
    assert set(paths) == {"comparison", "assignments", "profiles", "crosstab"}
    assert all(path.is_file() for path in paths.values())
    assert len(pd.read_csv(paths["assignments"])) == 120


def test_run_from_cli_prints_and_exports(synthetic, tmp_path):
    analyzer, customer_rfm, orders, _ = synthetic
    printed = []
    context = types.SimpleNamespace(
        customer_rfm=customer_rfm, analyzer=analyzer, rfm_orders=orders,
        settings={"random_state": 42, "paths": {"rfm_output": tmp_path / "outputs" / "rfm"},
                  "clustering": {"k_range": [2, 4], "stability_runs": 3}},
        output=printed.append)
    clustering.run_from_cli(context)
    text = "\n".join(printed)
    assert "Best model:" in text and "Cluster profiles" in text
    assert context.clustering_result.best_k == 3
    assert (tmp_path / "outputs" / "clustering" / "model_comparison.csv").is_file()


def test_menu_reports_too_few_customers(tiny_project):
    text, _ = run_menu(tiny_project, "7", "0")       # tiny project has only 2 buyers
    assert "Error: Too few purchasing customers" in text
