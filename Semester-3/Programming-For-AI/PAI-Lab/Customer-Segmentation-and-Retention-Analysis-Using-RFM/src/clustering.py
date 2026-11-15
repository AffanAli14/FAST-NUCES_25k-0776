"""Clustering comparison: K-Means vs agglomerative on RFM features.

Owner: Abdur Rafay Ahmed. Proposal §3.1: BaseSegmenter defines fit_predict()
and evaluate(); KMeansSegmenter and AgglomerativeSegmenter implement it.

Features: recency_days, frequency, monetary of purchasing customers,
log1p-transformed (they are heavily skewed) then standardised.
Clustering is exploratory - it is compared with the rule-based RFM
segments, not treated as a churn predictor.

Run from the project root (after `python main.py --batch`):
    python -m src.clustering
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.metrics import (
    adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score,
    normalized_mutual_info_score, silhouette_score,
)
from sklearn.preprocessing import StandardScaler

FEATURES = ["recency_days", "frequency", "monetary"]
DEFAULTS = {"k_range": [3, 8], "stability_runs": 10, "subsample_fraction": 0.8,
            "min_stability": 0.8}


# ------------------------------------------------------------------ models

class BaseSegmenter(ABC):
    """Shared interface: fit_predict() returns labels, evaluate() scores them."""

    name = "base"

    def __init__(self, n_clusters, random_state=42):
        if n_clusters < 2:
            raise ValueError("n_clusters must be at least 2")
        self.n_clusters = n_clusters
        self.random_state = random_state
        self.model = None
        self.labels_ = None

    @abstractmethod
    def _build_model(self):
        """Return an unfitted scikit-learn clustering estimator."""

    def fit_predict(self, features):
        features = np.asarray(features, dtype=float)
        if len(features) < self.n_clusters:
            raise ValueError(
                f"{self.name}: need at least {self.n_clusters} rows, got {len(features)}"
            )
        self.model = self._build_model()
        self.labels_ = self.model.fit_predict(features)
        return self.labels_

    def evaluate(self, features, labels=None):
        """Internal quality metrics (no ground truth exists for this data)."""
        labels = self.labels_ if labels is None else labels
        if labels is None:
            raise RuntimeError(f"{self.name}: call fit_predict() before evaluate()")
        if len(set(labels)) < 2:
            raise ValueError(f"{self.name}: evaluation needs at least 2 clusters")
        sizes = np.bincount(labels)
        return {
            "model": self.name,
            "k": self.n_clusters,
            "silhouette": float(silhouette_score(features, labels)),
            "davies_bouldin": float(davies_bouldin_score(features, labels)),
            "calinski_harabasz": float(calinski_harabasz_score(features, labels)),
            "smallest_cluster_pct": float(100 * sizes.min() / sizes.sum()),
        }

    def __repr__(self):
        return f"{type(self).__name__}(n_clusters={self.n_clusters})"


class KMeansSegmenter(BaseSegmenter):
    name = "K-Means"

    def _build_model(self):
        return KMeans(n_clusters=self.n_clusters, n_init=10, random_state=self.random_state)


class AgglomerativeSegmenter(BaseSegmenter):
    name = "Agglomerative (Ward)"

    def _build_model(self):
        # Ward linkage is deterministic; random_state is kept for a uniform interface.
        return AgglomerativeClustering(n_clusters=self.n_clusters, linkage="ward")


SEGMENTERS = [KMeansSegmenter, AgglomerativeSegmenter]


# ---------------------------------------------------------------- features

def prepare_features(customer_rfm):
    """Return (buyers table, scaled feature matrix) for purchasing customers."""
    missing = [c for c in FEATURES + ["customer_id"] if c not in customer_rfm.columns]
    if missing:
        raise ValueError(f"customer_rfm is missing columns: {missing}")
    buyers = customer_rfm.loc[customer_rfm["frequency"] > 0].reset_index(drop=True)
    if buyers.empty:
        raise ValueError("No purchasing customers to cluster")
    raw = buyers[FEATURES].astype(float).to_numpy()
    if np.isnan(raw).any() or (raw < 0).any():
        raise ValueError("RFM features must be non-negative and not missing")
    scaled = StandardScaler().fit_transform(np.log1p(raw))
    return buyers, scaled


# ------------------------------------------------------------- comparison

def compare_models(features, k_values, random_state=42, stability_runs=10,
                   subsample_fraction=0.8):
    """Fit every segmenter for every k; one row of quality + stability metrics each."""
    rows = []
    for k in k_values:
        for segmenter_cls in SEGMENTERS:
            segmenter = segmenter_cls(k, random_state)
            segmenter.fit_predict(features)
            row = segmenter.evaluate(features)
            row["stability_ari"] = subsample_stability(
                segmenter_cls, features, k, stability_runs, subsample_fraction, random_state)
            rows.append(row)
    return pd.DataFrame(rows)


def subsample_stability(segmenter_cls, features, k, runs=10, fraction=0.8, random_state=42):
    """Mean ARI between the full-data clustering and clusterings of random subsamples.

    1.0 = the same grouping every time; values near 0 = unstable clusters.
    """
    full = segmenter_cls(k, random_state).fit_predict(features)
    rng = np.random.default_rng(random_state)
    size = max(k, int(round(fraction * len(features))))
    scores = []
    for run in range(runs):
        idx = rng.choice(len(features), size=size, replace=False)
        sub = segmenter_cls(k, random_state + run + 1).fit_predict(features[idx])
        scores.append(adjusted_rand_score(full[idx], sub))
    return float(np.mean(scores))


def choose_best(comparison, min_stability=0.8):
    """Highest silhouette among stable configurations (stability_ari >= min_stability).

    If no configuration is stable enough, fall back to the highest silhouette
    overall. Ties go to the smaller k, then K-Means. Returns (model, k, was_stable).
    """
    stable = comparison.loc[comparison["stability_ari"] >= min_stability]
    pool = stable if not stable.empty else comparison
    ordered = pool.sort_values(["silhouette", "k", "model"], ascending=[False, True, False])
    best = ordered.iloc[0]
    return best["model"], int(best["k"]), not stable.empty


def profile_clusters(buyers, labels):
    """Size, mean R/F/M, revenue share and dominant RFM segment per cluster."""
    table = buyers.assign(cluster=labels)
    profile = table.groupby("cluster").agg(
        customers=("customer_id", "count"),
        mean_recency_days=("recency_days", "mean"),
        mean_frequency=("frequency", "mean"),
        mean_monetary=("monetary", "mean"),
        revenue=("monetary", "sum"),
    )
    profile["pct_customers"] = 100 * profile["customers"] / profile["customers"].sum()
    profile["pct_revenue"] = 100 * profile["revenue"] / profile["revenue"].sum()
    if "segment" in table.columns:
        profile["dominant_segment"] = table.groupby("cluster")["segment"].agg(
            lambda s: s.value_counts().index[0])
        profile["dominant_segment_pct"] = table.groupby("cluster")["segment"].agg(
            lambda s: 100 * s.value_counts().iloc[0] / len(s))
    # Order clusters from most to least valuable so labels read naturally.
    profile = profile.sort_values("mean_monetary", ascending=False)
    return profile.round(2).reset_index()


# ----------------------------------------------------------------- result

@dataclass
class ClusteringResult:
    comparison: pd.DataFrame          # quality + stability metrics for every (model, k)
    best_model: str
    best_k: int
    best_is_stable: bool              # False -> no configuration reached min_stability
    assignments: pd.DataFrame         # customer_id, segment, cluster (both models)
    profiles: pd.DataFrame            # per cluster of the best model
    crosstab: pd.DataFrame            # RFM segment x cluster (best model)
    agreement: dict                   # ARI / NMI between best clustering and RFM segments

    def summary_lines(self):
        best_row = self.comparison.loc[
            (self.comparison["model"] == self.best_model) & (self.comparison["k"] == self.best_k)
        ].iloc[0]
        lines = [
            f"Best model: {self.best_model} with k={self.best_k} "
            f"(silhouette {best_row['silhouette']:.3f}, "
            f"Davies-Bouldin {best_row['davies_bouldin']:.3f}, "
            f"stability ARI {best_row['stability_ari']:.3f})",
            "Selection: highest silhouette among configurations whose clusters stay "
            "stable on 80% subsamples" if self.best_is_stable else
            "Warning: no configuration met the stability threshold; "
            "picked the highest silhouette overall",
            f"Agreement with RFM segments: ARI {self.agreement['ari']:.3f}, "
            f"NMI {self.agreement['nmi']:.3f}",
        ]
        return lines


def run_clustering(customer_rfm, settings=None):
    """Compare both models over k_range, pick the best, profile its clusters."""
    settings = settings or {}
    options = {**DEFAULTS, **settings.get("clustering", {})}
    random_state = settings.get("random_state", 42)
    k_low, k_high = options["k_range"]
    if not 2 <= k_low <= k_high:
        raise ValueError(f"clustering.k_range must be [low, high] with 2 <= low <= high, "
                         f"got {options['k_range']}")

    buyers, features = prepare_features(customer_rfm)
    k_values = [k for k in range(k_low, k_high + 1) if k < len(buyers)]
    if not k_values:
        raise ValueError(f"Too few purchasing customers ({len(buyers)}) for k_range "
                         f"{options['k_range']}")

    comparison = compare_models(features, k_values, random_state,
                                options["stability_runs"], options["subsample_fraction"])
    best_model, best_k, best_is_stable = choose_best(comparison, options["min_stability"])

    assignments = buyers[["customer_id"]].copy()
    if "segment" in buyers.columns:
        assignments["segment"] = buyers["segment"]
    labels_by_model = {}
    for cls in SEGMENTERS:
        labels = _relabel_by_value(buyers, cls(best_k, random_state).fit_predict(features))
        labels_by_model[cls.name] = labels
        column = "kmeans_cluster" if cls is KMeansSegmenter else "agglomerative_cluster"
        assignments[column] = labels

    best_labels = labels_by_model[best_model]
    assignments["best_cluster"] = best_labels

    profiles = profile_clusters(buyers, best_labels)
    if "segment" in buyers.columns:
        crosstab = pd.crosstab(buyers["segment"], best_labels,
                               rownames=["segment"], colnames=["cluster"])
        agreement = {
            "ari": float(adjusted_rand_score(buyers["segment"], best_labels)),
            "nmi": float(normalized_mutual_info_score(buyers["segment"], best_labels)),
        }
    else:
        crosstab = pd.DataFrame()
        agreement = {"ari": float("nan"), "nmi": float("nan")}

    return ClusteringResult(comparison.round(4), best_model, best_k, best_is_stable,
                            assignments, profiles, crosstab, agreement)


def _relabel_by_value(buyers, labels):
    """Renumber clusters 0..k-1 from highest to lowest mean monetary value."""
    means = pd.Series(buyers["monetary"].to_numpy()).groupby(labels).mean()
    order = means.sort_values(ascending=False).index
    mapping = {old: new for new, old in enumerate(order)}
    return np.array([mapping[label] for label in labels])


def export(result, output_dir):
    """Write the clustering CSVs; return a dict of paths."""
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    paths = {
        "comparison": folder / "model_comparison.csv",
        "assignments": folder / "customer_clusters.csv",
        "profiles": folder / "cluster_profiles.csv",
        "crosstab": folder / "segment_vs_cluster.csv",
    }
    result.comparison.to_csv(paths["comparison"], index=False)
    result.assignments.to_csv(paths["assignments"], index=False)
    result.profiles.to_csv(paths["profiles"], index=False)
    result.crosstab.to_csv(paths["crosstab"])
    return paths


def output_dir(settings):
    """outputs/clustering next to outputs/rfm."""
    return Path(settings["paths"]["rfm_output"]).parent / "clustering"


def run_from_cli(context):
    """Menu option 7."""
    result = run_clustering(context.customer_rfm, context.settings)
    context.clustering_result = result          # reused by the report (option 9)
    paths = export(result, output_dir(context.settings))

    out = context.output
    table = result.comparison[["model", "k", "silhouette", "davies_bouldin",
                               "stability_ari", "smallest_cluster_pct"]]
    out(table.to_string(index=False))
    out("")
    for line in result.summary_lines():
        out(line)
    out("\nCluster profiles (best model, most valuable first):")
    columns = ["cluster", "customers", "pct_customers", "mean_recency_days",
               "mean_frequency", "mean_monetary", "pct_revenue"]
    columns += [c for c in ("dominant_segment",) if c in result.profiles.columns]
    out(result.profiles[columns].to_string(index=False))
    out(f"\nWrote clustering results to {paths['comparison'].parent}")


if __name__ == "__main__":
    from src.config import load_settings
    settings = load_settings()
    rfm_path = Path(settings["paths"]["rfm_output"]) / "customer_rfm.csv"
    if not rfm_path.is_file():
        raise SystemExit(f"{rfm_path} not found - run `python main.py --batch` first")
    res = run_clustering(pd.read_csv(rfm_path), settings)
    export(res, output_dir(settings))
    print(res.comparison.to_string(index=False))
    print("\n".join(res.summary_lines()))
