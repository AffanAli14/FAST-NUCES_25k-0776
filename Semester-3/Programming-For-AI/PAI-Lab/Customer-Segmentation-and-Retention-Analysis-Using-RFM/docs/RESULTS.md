# Results — Clustering Comparison and Report

Owner: Abdur Rafay Ahmed · Branch `feature/rafay-clustering-reporting` · Generated on the seeded synthetic dataset (snapshot 2026-10-01).
Reproduce: `python main.py` → option 7 (clustering) and 9 (report), or `python -m src.clustering` / `python -m src.reporting`. Outputs go to `outputs/clustering/` and `outputs/report/` (git-ignored).

## 1. Method

| Step | Choice | Why |
|---|---|---|
| Customers | the 1,700 with ≥ 1 delivered order | the 100 non-buyers have no R/F/M to cluster |
| Features | `recency_days`, `frequency`, `monetary` → `log1p` → `StandardScaler` | all three are heavily right-skewed (F median 2, max 28; M max 5,519) |
| Models | `KMeansSegmenter` (k-means++, 10 starts, seed 42) and `AgglomerativeSegmenter` (Ward linkage) | proposal §3.1; both inherit `BaseSegmenter` (`fit_predict`, `evaluate`) |
| k tried | 3–8 (`config/settings.json → clustering.k_range`) | k = 2 only splits "active vs gone", too coarse for retention actions |
| Quality | silhouette (main), Davies–Bouldin, Calinski–Harabasz, smallest cluster % | no ground-truth labels exist, so only internal metrics apply |
| Stability | mean Adjusted Rand Index between the full-data clustering and 10 clusterings of random 80% subsamples | proposal §3: "silhouette and stability checks" |
| Selection | highest silhouette **among configurations with stability ≥ 0.8**; if none, highest silhouette overall (flagged) | silhouette alone picked an unstable model (see §2) |

## 2. Model comparison

| Model | k | Silhouette ↑ | Davies–Bouldin ↓ | Stability (ARI) ↑ | Smallest cluster |
|---|---|---|---|---|---|
| K-Means | 3 | 0.380 | 0.899 | 0.987 | 17.9% |
| Agglomerative | 3 | **0.406** | 0.868 | 0.666 | 9.2% |
| **K-Means** | **4** | **0.395** | **0.874** | **0.980** | **15.5%** |
| Agglomerative | 4 | 0.361 | 0.879 | 0.672 | 9.2% |
| K-Means | 5 | 0.373 | 0.857 | 0.975 | 13.4% |
| Agglomerative | 5 | 0.324 | 0.879 | 0.638 | 9.2% |
| K-Means | 6 | 0.341 | 0.936 | 0.920 | 11.3% |
| Agglomerative | 6 | 0.314 | 1.027 | 0.628 | 9.2% |
| K-Means | 7 | 0.338 | 0.930 | 0.896 | 5.4% |
| Agglomerative | 7 | 0.317 | 0.958 | 0.662 | 9.2% |
| K-Means | 8 | 0.326 | 0.973 | 0.800 | 5.2% |
| Agglomerative | 8 | 0.301 | 0.988 | 0.658 | 5.4% |

**Chosen: K-Means, k = 4.** Agglomerative k = 3 has the single highest silhouette (0.406), but its clusters change substantially when 20% of customers are left out (ARI 0.67). Ward linkage commits to early merges, so small data changes reshape the tree. K-Means is stable (ARI ≥ 0.98 up to k = 5), and k = 4 has its best silhouette. Silhouette values around 0.4 mean the groups are real but overlapping, which is expected for customer behaviour along a continuum.

Chart: `outputs/report/cluster_comparison.png`.

## 3. The four clusters (K-Means, numbered by average spend)

| Cluster | Customers | Avg recency (days) | Avg orders | Avg spend | Share of revenue | Largest RFM segment |
|---|---|---|---|---|---|---|
| 0 | 288 (16.9%) | 32 | 13.8 | 2,032 | **52.8%** | Champions (96%) |
| 1 | 510 (30.0%) | 194 | 5.3 | 765 | 35.1% | At Risk (31%), then Loyal, Needs Attention, Champions |
| 2 | 639 (37.6%) | 363 | 1.3 | 151 | 8.7% | Inactive (74%) |
| 3 | 263 (15.5%) | 60 | 1.1 | 144 | 3.4% | New (92%) |

Reading: **0** = current best customers · **1** = repeat buyers who are drifting (the main win-back pool, a third of revenue) · **2** = one-off buyers who left long ago · **3** = recent first-time buyers.

## 4. Agreement with the rule-based RFM segments

| | Cluster 0 | Cluster 1 | Cluster 2 | Cluster 3 |
|---|---|---|---|---|
| Champions | 276 | 88 | 0 | 0 |
| Loyal | 5 | 139 | 0 | 0 |
| New | 0 | 4 | 0 | 242 |
| At Risk | 0 | 158 | 27 | 0 |
| Inactive | 0 | 22 | 473 | 0 |
| Needs Attention | 7 | 99 | 139 | 21 |

ARI 0.528, NMI 0.608: the data-driven clusters largely rediscover the RFM segments without being told about them. The main difference is that K-Means merges Loyal, At Risk and part of Champions into one "repeat buyer" cluster, because their spend and frequency are similar and only recency separates them. The RFM rules split that group on purpose so the business can treat drifting customers differently. **Needs Attention** spreads across clusters, which confirms it is a catch-all rather than a natural group.

Chart: `outputs/report/segment_vs_cluster.png`.

## 5. Report outputs (`outputs/report/`)

| File | Content |
|---|---|
| `segment_overview.png` | share of customers vs share of revenue per segment |
| `rfm_distributions.png` | recency, frequency, monetary histograms (1,700 buyers) |
| `spending_by_segment.png` | spend per customer by segment (box plot, log scale) |
| `monthly_revenue.png` | delivered net revenue per month, Oct 2024 – Sep 2026 |
| `cluster_comparison.png` | silhouette and stability vs k for both models |
| `segment_vs_cluster.png` | RFM segment × cluster heatmap |
| `segment_summary.csv`, `monthly_revenue.csv`, `cluster_profiles.csv`, `model_comparison.csv` | tables behind the charts |
| `report_summary.txt` | headline numbers, findings, clustering summary, suggested actions |

Headline findings: Champions are 20.2% of customers but 58.7% of revenue; Inactive is the largest segment (27.5%); revenue grows over the period as the customer base grows (peak August 2026, 124,065), with a holiday jump in November 2025.

## 6. Limitations

- Synthetic data: the generator plants behaviour types but does not save them, so cluster accuracy against a ground truth cannot be measured. Results are descriptive, not evidence of any retention effect.
- Only three features: clusters reflect purchasing behaviour only, not demographics, channel or products (the NLP profiles add product interest).
- K-Means assumes roughly spherical groups in the scaled space; overlapping segments (silhouette ≈ 0.4) are expected.
- The selection rule's thresholds (k 3–8, stability ≥ 0.8) are documented choices and can be changed in `config/settings.json`.

## 7. Tests

`tests/test_clustering.py` (class design, recovery of planted groups, metrics, stability, selection rule, reproducibility, exports, CLI), `tests/test_reporting.py` (every chart and file, monthly totals, summary text, CLI reuse of clustering), `tests/test_integration_clustering_reporting.py` (real data: chosen model, cluster–segment alignment, full report).
