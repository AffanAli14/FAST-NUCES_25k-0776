"""RFM engine: Recency, Frequency, Monetary metrics, 1-5 scores and segments.

Implements docs/RFM_SPEC.md (decisions S1-S3). Input is the output of
src.data_validation.prepare_rfm_orders (Phase 1) plus the customers table.

Typical use:
    analyzer = RFMAnalyzer(snapshot_date="2026-10-01")
    result = analyzer.run(rfm_orders, customers)
    analyzer.export("outputs/rfm")

Run from the project root to build the RFM outputs:
    python -m src.rfm_analysis
"""
from pathlib import Path

import numpy as np
import pandas as pd

NO_PURCHASE = "No Qualifying Purchase"
DEFAULT_ACTION = "Targeted category offers"

# Decision S3: checked top to bottom, the first matching rule wins.
# Each rule is (segment, condition on the scored table, suggested action).
SEGMENT_RULES = [
    ("Champions",
     lambda df: (df["r_score"] >= 4) & (df["f_score"] >= 4) & (df["m_score"] >= 4),
     "Reward, early access, referral ask"),
    ("Loyal",
     lambda df: (df["f_score"] >= 4) & (df["r_score"] >= 3),
     "Loyalty programme, upsell"),
    ("New",
     lambda df: (df["f_score"] == 1) & (df["r_score"] >= 4),
     "Onboarding sequence, second-order incentive"),
    ("At Risk",
     lambda df: (df["r_score"] <= 2) & (df["f_score"] >= 3),
     "Personal win-back, survey why they left"),
    ("Inactive",
     lambda df: df["r_score"] <= 2,
     "Low-cost re-engagement, or let go"),
]
FALLBACK_SEGMENT = "Needs Attention"

SEGMENT_ORDER = [name for name, _, _ in SEGMENT_RULES] + [FALLBACK_SEGMENT, NO_PURCHASE]
SEGMENT_ACTIONS = {name: action for name, _, action in SEGMENT_RULES}
SEGMENT_ACTIONS[FALLBACK_SEGMENT] = DEFAULT_ACTION
SEGMENT_ACTIONS[NO_PURCHASE] = "Welcome / first-purchase offer"

ORDER_COLUMNS = ["order_id", "customer_id", "order_datetime", "net_product_revenue"]
OUTPUT_COLUMNS = [
    "customer_id", "last_order_date", "recency_days", "frequency", "monetary",
    "r_score", "f_score", "m_score", "rfm_code", "rfm_total", "segment",
]


def label_segments(scored):
    """Return the segment name for each row of a table with r/f/m_score columns.

    Applies SEGMENT_RULES in order (first match wins); rows matching no rule
    get FALLBACK_SEGMENT. All rows must be purchasing customers (scores set).
    """
    conditions = [rule(scored).to_numpy(dtype=bool) for _, rule, _ in SEGMENT_RULES]
    names = [name for name, _, _ in SEGMENT_RULES]
    return np.select(conditions, names, default=FALLBACK_SEGMENT)


class RFMAnalyzer:
    """Calculates RFM metrics, scores and segments for every customer."""

    def __init__(self, snapshot_date="2026-10-01", frequency_bins=(1, 2, 3, 5, 9),
                 score_groups=5):
        bins = list(frequency_bins)
        if len(bins) != score_groups or bins != sorted(set(bins)) or bins[0] != 1:
            raise ValueError(
                f"frequency_bins must be {score_groups} increasing lower bounds "
                f"starting at 1, got {bins}"
            )
        self.snapshot_date = pd.Timestamp(snapshot_date).normalize()
        self.frequency_bins = tuple(bins)
        self.score_groups = score_groups
        self._metrics = None
        self._stage = None  # None -> "calculated" -> "scored" -> "segmented"

    @classmethod
    def from_settings(cls, settings):
        """Build an analyzer from the dict returned by src.config.load_settings."""
        return cls(
            snapshot_date=settings["snapshot_date"],
            frequency_bins=settings["rfm"]["frequency_bins"],
            score_groups=settings["rfm"]["score_groups"],
        )

    @property
    def customer_metrics(self):
        """A copy of the current customer table (None before calculate())."""
        return None if self._metrics is None else self._metrics.copy()

    # ------------------------------------------------------------------ steps

    def calculate(self, rfm_orders, customers):
        """Compute recency, frequency and monetary for every customer.

        Customers with no qualifying order are kept with frequency 0,
        monetary 0.0 and an empty recency.
        """
        self._check_inputs(rfm_orders, customers)

        orders = rfm_orders.copy()
        orders["order_date"] = pd.to_datetime(orders["order_datetime"]).dt.normalize()

        per_customer = orders.groupby("customer_id").agg(
            last_order_date=("order_date", "max"),
            frequency=("order_id", "nunique"),
            monetary=("net_product_revenue", "sum"),
        )

        metrics = (
            customers[["customer_id"]]
            .drop_duplicates()
            .merge(per_customer, on="customer_id", how="left")
            .sort_values("customer_id")
            .reset_index(drop=True)
        )

        metrics["recency_days"] = (
            (self.snapshot_date - metrics["last_order_date"]).dt.days.astype("Int64")
        )
        if (metrics["recency_days"] < 0).any():
            raise ValueError("Orders found after the snapshot date")

        metrics["frequency"] = metrics["frequency"].fillna(0).astype(int)
        metrics["monetary"] = metrics["monetary"].fillna(0.0).round(2)

        self._metrics = metrics
        self._stage = "calculated"
        return self.customer_metrics

    def score(self):
        """Assign 1-5 R, F and M scores to purchasing customers (higher = better)."""
        self._require("calculated")
        metrics = self._metrics
        buyers = metrics["frequency"] > 0

        # S1: quintiles on rank. Rows are sorted by customer_id, so
        # rank(method="first") breaks ties by customer_id deterministically.
        # Recency is ranked descending so the most recent customers score 5.
        recency = metrics.loc[buyers, "recency_days"].astype(float)
        monetary = metrics.loc[buyers, "monetary"]
        r_scores = self._rank_to_score(recency.rank(method="first", ascending=False))
        m_scores = self._rank_to_score(monetary.rank(method="first", ascending=True))

        # S2: fixed frequency bands, e.g. bins (1,2,3,5,9): 1->1, 2->2, 3-4->3, 5-8->4, 9+->5
        f_scores = np.searchsorted(
            self.frequency_bins, metrics.loc[buyers, "frequency"].to_numpy(), side="right"
        )

        for column in ("r_score", "f_score", "m_score"):
            metrics[column] = pd.Series(pd.NA, index=metrics.index, dtype="Int64")
        metrics.loc[buyers, "r_score"] = r_scores
        metrics.loc[buyers, "f_score"] = f_scores
        metrics.loc[buyers, "m_score"] = m_scores

        metrics["rfm_total"] = metrics["r_score"] + metrics["f_score"] + metrics["m_score"]
        metrics["rfm_code"] = (
            metrics["r_score"].astype("string")
            + metrics["f_score"].astype("string")
            + metrics["m_score"].astype("string")
        )

        self._stage = "scored"
        return self.customer_metrics

    def assign_segments(self):
        """Label every customer with exactly one segment (decision S3)."""
        self._require("scored")
        metrics = self._metrics
        buyers = metrics["frequency"] > 0

        metrics["segment"] = NO_PURCHASE
        metrics.loc[buyers, "segment"] = label_segments(metrics.loc[buyers])

        self._metrics = metrics[OUTPUT_COLUMNS]
        self._stage = "segmented"
        return self.customer_metrics

    def run(self, rfm_orders, customers):
        """calculate() -> score() -> assign_segments() in one call."""
        self.calculate(rfm_orders, customers)
        self.score()
        return self.assign_segments()

    # --------------------------------------------------------------- results

    def summary(self):
        """One row per segment: size, revenue share, mean R/F/M, suggested action."""
        self._require("segmented")
        metrics = self._metrics

        grouped = metrics.groupby("segment").agg(
            customers=("customer_id", "count"),
            revenue=("monetary", "sum"),
            mean_recency_days=("recency_days", "mean"),
            mean_frequency=("frequency", "mean"),
            mean_monetary=("monetary", "mean"),
        )
        table = grouped.reindex(SEGMENT_ORDER)
        table["customers"] = table["customers"].fillna(0).astype(int)
        table["revenue"] = table["revenue"].fillna(0.0)

        total_customers = table["customers"].sum()
        total_revenue = table["revenue"].sum()
        table["pct_customers"] = 100 * table["customers"] / total_customers
        table["pct_revenue"] = (
            100 * table["revenue"] / total_revenue if total_revenue else 0.0
        )
        table["suggested_action"] = [SEGMENT_ACTIONS[name] for name in table.index]

        columns = ["customers", "pct_customers", "revenue", "pct_revenue",
                   "mean_recency_days", "mean_frequency", "mean_monetary",
                   "suggested_action"]
        table = table[columns].astype({"mean_recency_days": float})
        return table.round(2).rename_axis("segment").reset_index()

    def get_customer(self, customer_id):
        """Return one customer's RFM row as a dict, or raise KeyError."""
        self._require("segmented")
        match = self._metrics.loc[self._metrics["customer_id"] == customer_id]
        if match.empty:
            raise KeyError(f"Unknown customer ID: {customer_id}")
        return match.iloc[0].to_dict()

    def export(self, output_dir):
        """Write customer_rfm.csv and segment_summary.csv; return their paths."""
        self._require("segmented")
        folder = Path(output_dir)
        folder.mkdir(parents=True, exist_ok=True)

        customers_path = folder / "customer_rfm.csv"
        summary_path = folder / "segment_summary.csv"

        table = self.customer_metrics
        table["last_order_date"] = table["last_order_date"].dt.strftime("%Y-%m-%d")
        table.to_csv(customers_path, index=False)
        self.summary().to_csv(summary_path, index=False)

        return {"customers": customers_path, "summary": summary_path}

    # --------------------------------------------------------------- helpers

    def _rank_to_score(self, ranks):
        """Map ranks 1..n onto equal-sized groups 1..score_groups."""
        n = len(ranks)
        if n == 0:
            return ranks.astype(int)
        return np.ceil(ranks * self.score_groups / n).astype(int)

    def _require(self, stage):
        order = ["calculated", "scored", "segmented"]
        if self._stage is None or order.index(self._stage) < order.index(stage):
            raise RuntimeError(
                f"RFMAnalyzer: step '{stage}' has not been run yet "
                "(call calculate(), score(), assign_segments() in order, or run())"
            )

    @staticmethod
    def _check_inputs(rfm_orders, customers):
        missing = [c for c in ORDER_COLUMNS if c not in rfm_orders.columns]
        if missing:
            raise ValueError(f"RFM orders are missing columns: {missing}")
        if "customer_id" not in customers.columns:
            raise ValueError("Customers table is missing 'customer_id'")
        if rfm_orders[ORDER_COLUMNS].isna().any().any():
            raise ValueError("RFM orders contain missing values")
        if rfm_orders["order_id"].duplicated().any():
            raise ValueError("RFM orders contain duplicate order IDs")
        if (~rfm_orders["customer_id"].isin(customers["customer_id"])).any():
            raise ValueError("RFM orders reference unknown customer IDs")
        if (rfm_orders["net_product_revenue"] <= 0).any():
            raise ValueError("RFM orders contain non-positive revenue")


def build_rfm(settings=None):
    """Load raw data with the Phase 1 pipeline, run RFM and export results."""
    from src.config import load_settings
    from src.data_ingestion import load_project_data
    from src.data_validation import prepare_rfm_orders

    settings = settings or load_settings()
    raw_folder = settings["paths"]["raw_data"]
    if not Path(raw_folder).is_dir():
        raise FileNotFoundError(
            f"Raw data folder not found: {raw_folder} "
            "(run scripts/make_rich_dataset.py from the project root first)"
        )

    data = load_project_data(raw_folder)
    rfm_orders = prepare_rfm_orders(
        data["orders"], data["customers"], snapshot_date=settings["snapshot_date"]
    )

    analyzer = RFMAnalyzer.from_settings(settings)
    analyzer.run(rfm_orders, data["customers"])
    paths = analyzer.export(settings["paths"]["rfm_output"])
    return analyzer, paths


if __name__ == "__main__":
    rfm, written = build_rfm()
    with pd.option_context("display.width", 160, "display.max_columns", 20):
        print(rfm.summary().drop(columns="suggested_action").to_string(index=False))
    for label, path in written.items():
        print(f"Wrote {label}: {path}")
