"""Charts, CSV exports and a text summary of the analysis.

Owner: Abdur Rafay Ahmed. Proposal §3.1: ReportBuilder with plot(),
export_csv() and write_summary(), composing RFM, clustering and NLP
results into outputs/report/.

Uses Matplotlib's object-oriented API (no pyplot), so it works headless
and never opens windows. Run from the project root:
    python -m src.reporting
"""
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

from src.rfm_analysis import NO_PURCHASE, SEGMENT_ORDER

# Chart theme (dataviz reference palette, light mode).
SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT_SECONDARY = "#52514e"
GRID = "#e4e3df"
SERIES = ["#2a78d6", "#eb6834"]            # categorical slots 1-2: blue, orange
SEQUENTIAL = ["#cde2fb", "#86b6ef", "#3987e5", "#1c5cab", "#0d366b"]
DPI = 150


def _figure(width, height, ncols=1):
    fig = Figure(figsize=(width, height), dpi=DPI, facecolor=SURFACE,
                 layout="constrained")
    axes = fig.subplots(1, ncols, squeeze=False)[0]
    for ax in axes:
        ax.set_facecolor(SURFACE)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.spines["bottom"].set_color(GRID)
        ax.tick_params(colors=TEXT_SECONDARY, labelsize=8, length=0)
        ax.grid(True, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)
    return fig, axes


def _title(ax, title, subtitle=None):
    ax.set_title(title, loc="left", fontsize=11, color=TEXT, fontweight="bold",
                 pad=18 if subtitle else 8)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=8,
                color=TEXT_SECONDARY, va="bottom")


THOUSANDS = FuncFormatter(lambda value, _: f"{value:,.0f}")


def _plain_log_axis(axis):
    """Log scale labelled 10, 100, 1,000 instead of 10^1, 10^2, 10^3."""
    axis.set_major_locator(LogLocator(base=10))
    axis.set_major_formatter(THOUSANDS)
    axis.set_minor_formatter(NullFormatter())


def _axis_label(ax, x=None, y=None):
    if x:
        ax.set_xlabel(x, fontsize=8, color=TEXT_SECONDARY)
    if y:
        ax.set_ylabel(y, fontsize=8, color=TEXT_SECONDARY)


def monthly_revenue(rfm_orders):
    """Delivered net product revenue and order count per calendar month."""
    months = pd.to_datetime(rfm_orders["order_datetime"]).dt.to_period("M")
    table = rfm_orders.groupby(months).agg(
        orders=("order_id", "nunique"), revenue=("net_product_revenue", "sum"))
    table.index = table.index.astype(str)
    return table.round(2).rename_axis("month").reset_index()


class ReportBuilder:
    """Builds charts, CSVs and a text summary from the analysis results."""

    def __init__(self, customer_rfm, segment_summary, rfm_orders, output_dir,
                 clustering=None, snapshot_date="2026-10-01", text_profile=None):
        required = {"customer_id", "recency_days", "frequency", "monetary", "segment"}
        missing = required - set(customer_rfm.columns)
        if missing:
            raise ValueError(f"customer_rfm is missing columns: {sorted(missing)}")
        self.customer_rfm = customer_rfm
        self.summary = segment_summary
        self.rfm_orders = rfm_orders
        self.output_dir = Path(output_dir)
        self.clustering = clustering
        self.text_profile = text_profile    # src.text_profiler.TextProfileResult (optional)
        self.snapshot_date = snapshot_date
        self.written = {}

    # ----------------------------------------------------------------- plot

    def plot(self):
        """Write every chart as PNG; return {name: path}."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        charts = {
            "segment_overview": self._segment_overview,
            "rfm_distributions": self._rfm_distributions,
            "spending_by_segment": self._spending_by_segment,
            "monthly_revenue": self._monthly_revenue,
        }
        if self.clustering is not None:
            charts["cluster_comparison"] = self._cluster_comparison
            charts["segment_vs_cluster"] = self._segment_vs_cluster
        if self.text_profile is not None:
            charts["segment_category_mix"] = self._segment_category_mix

        paths = {}
        for name, draw in charts.items():
            fig = draw()
            path = self.output_dir / f"{name}.png"
            fig.savefig(path, facecolor=SURFACE)
            paths[name] = path
        self._record(paths)
        return paths

    def _segment_overview(self):
        table = self.summary.set_index("segment").reindex(SEGMENT_ORDER).iloc[::-1]
        fig, (ax,) = _figure(7.5, 4.2)
        y = np.arange(len(table))
        height = 0.38
        bars = [
            (table["pct_customers"], "Share of customers", SERIES[0], y + height / 2 + 0.01),
            (table["pct_revenue"], "Share of revenue", SERIES[1], y - height / 2 - 0.01),
        ]
        for values, label, color, pos in bars:
            ax.barh(pos, values, height=height, color=color, label=label)
            for yy, value in zip(pos, values):
                ax.text(value + 0.8, yy, f"{value:.1f}%", va="center", fontsize=7,
                        color=TEXT_SECONDARY)
        ax.set_yticks(y, table.index, fontsize=8, color=TEXT)
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, max(table["pct_customers"].max(), table["pct_revenue"].max()) * 1.15)
        _axis_label(ax, x="% of total")
        ax.legend(loc="lower right", frameon=False, fontsize=8, labelcolor=TEXT)
        _title(ax, "Customers and revenue by RFM segment",
               "Champions are a fifth of customers but bring in most of the revenue")
        return fig

    def _rfm_distributions(self):
        buyers = self.customer_rfm.loc[self.customer_rfm["frequency"] > 0]
        fig, axes = _figure(10, 3.2, ncols=3)
        specs = [
            ("recency_days", "Recency", "days since last delivered order", None),
            ("frequency", "Frequency", "delivered orders", None),
            ("monetary", "Monetary", "net product revenue (log scale)", "log"),
        ]
        for ax, (column, title, xlabel, scale) in zip(axes, specs):
            values = buyers[column].astype(float)
            if scale == "log":
                bins = np.logspace(np.log10(values.min()), np.log10(values.max()), 30)
                ax.set_xscale("log")
                _plain_log_axis(ax.xaxis)
            elif column == "frequency":
                bins = np.arange(0.5, values.max() + 1.5, 1)
            else:
                bins = 30
            ax.hist(values, bins=bins, color=SERIES[0], edgecolor=SURFACE, linewidth=0.6)
            ax.grid(axis="x", visible=False)
            _axis_label(ax, x=xlabel, y="customers" if column == "recency_days" else None)
            _title(ax, title)
        fig.suptitle(f"RFM distributions — {len(buyers):,} purchasing customers",
                     x=0.01, ha="left", fontsize=11, color=TEXT, fontweight="bold")
        return fig

    def _spending_by_segment(self):
        buyers = self.customer_rfm.loc[self.customer_rfm["segment"] != NO_PURCHASE]
        order = [s for s in SEGMENT_ORDER if s in set(buyers["segment"])][::-1]
        data = [buyers.loc[buyers["segment"] == s, "monetary"].astype(float) for s in order]
        fig, (ax,) = _figure(7.5, 4)
        ax.boxplot(
            data, orientation="horizontal", widths=0.55, patch_artist=True,
            tick_labels=order, showfliers=True,
            boxprops={"facecolor": "#b7d3f6", "edgecolor": SERIES[0], "linewidth": 1},
            medianprops={"color": "#0d366b", "linewidth": 2},
            whiskerprops={"color": SERIES[0]}, capprops={"color": SERIES[0]},
            flierprops={"marker": "o", "markersize": 3, "markerfacecolor": SERIES[0],
                        "markeredgecolor": SURFACE, "alpha": 0.6},
        )
        ax.set_xscale("log")
        _plain_log_axis(ax.xaxis)
        ax.tick_params(axis="y", labelsize=8, labelcolor=TEXT)
        ax.grid(axis="y", visible=False)
        _axis_label(ax, x="net product revenue per customer (log scale)")
        _title(ax, "Spending per customer by segment", "Box = middle 50%, line = median")
        return fig

    def _monthly_revenue(self):
        table = monthly_revenue(self.rfm_orders)
        fig, (ax,) = _figure(8, 3.6)
        x = np.arange(len(table))
        ax.plot(x, table["revenue"], color=SERIES[0], linewidth=2)
        ax.scatter(x, table["revenue"], s=18, color=SERIES[0], edgecolor=SURFACE,
                   linewidth=1, zorder=3)
        peak = int(table["revenue"].idxmax())
        ax.annotate(f"peak {table.loc[peak, 'month']}: {table.loc[peak, 'revenue']:,.0f}",
                    (peak, table.loc[peak, "revenue"]), xytext=(-8, 4), ha="right",
                    textcoords="offset points", fontsize=7, color=TEXT_SECONDARY)
        step = max(1, len(table) // 8)
        ax.set_xticks(x[::step], table["month"][::step], fontsize=7)
        ax.set_ylim(0, table["revenue"].max() * 1.15)
        ax.yaxis.set_major_formatter(THOUSANDS)
        ax.grid(axis="x", visible=False)
        _axis_label(ax, y="net product revenue")
        _title(ax, "Monthly revenue (delivered orders)",
               "Revenue rises as the customer base grows, with a holiday jump each "
               "November; shipping excluded")
        return fig

    def _cluster_comparison(self):
        comparison = self.clustering.comparison
        fig, axes = _figure(10, 3.4, ncols=2)
        metrics = [("silhouette", "Silhouette score (higher = better separated)"),
                   ("stability_ari", "Stability on 80% subsamples (ARI, 1 = identical)")]
        models = list(dict.fromkeys(comparison["model"]))
        for ax, (column, title) in zip(axes, metrics):
            for color, model in zip(SERIES, models):
                rows = comparison.loc[comparison["model"] == model]
                ax.plot(rows["k"], rows[column], color=color, linewidth=2, marker="o",
                        markersize=5, markeredgecolor=SURFACE, label=model)
            ax.set_ylim(0, 1.05)
            ax.set_xticks(sorted(comparison["k"].unique()))
            ax.grid(axis="x", visible=False)
            _axis_label(ax, x="number of clusters (k)")
            _title(ax, title)
        best = comparison.loc[(comparison["model"] == self.clustering.best_model)
                              & (comparison["k"] == self.clustering.best_k)].iloc[0]
        axes[0].annotate(f"chosen: {best['model']}, k={best['k']}",
                         (best["k"], best["silhouette"]), xytext=(8, 12),
                         textcoords="offset points", fontsize=7, color=TEXT,
                         arrowprops={"arrowstyle": "-", "color": TEXT_SECONDARY,
                                     "linewidth": 0.8})
        axes[1].axhline(0.8, color=TEXT_SECONDARY, linewidth=0.8, linestyle="--")
        axes[1].text(comparison["k"].min(), 0.82, "stability threshold", fontsize=7,
                     color=TEXT_SECONDARY)
        axes[0].legend(loc="lower left", frameon=False, fontsize=8, labelcolor=TEXT)
        return fig

    def _segment_vs_cluster(self):
        table = self.clustering.crosstab
        order = [s for s in SEGMENT_ORDER if s in table.index]
        table = table.reindex(order)
        fig, (ax,) = _figure(6.5, 4)
        ax.grid(False)
        ax.spines["bottom"].set_visible(False)
        cmap = LinearSegmentedColormap.from_list("seq_blue", SEQUENTIAL)
        image = ax.imshow(table.to_numpy(), cmap=cmap, aspect="auto")
        ax.set_xticks(range(table.shape[1]), [f"Cluster {c}" for c in table.columns],
                      fontsize=8, color=TEXT)
        ax.set_yticks(range(table.shape[0]), table.index, fontsize=8, color=TEXT)
        threshold = table.to_numpy().max() * 0.55
        for (i, j), value in np.ndenumerate(table.to_numpy()):
            ax.text(j, i, f"{value}", ha="center", va="center", fontsize=8,
                    color=SURFACE if value > threshold else TEXT)
        colorbar = fig.colorbar(image, ax=ax, shrink=0.8)
        colorbar.outline.set_visible(False)
        colorbar.ax.tick_params(labelsize=7, colors=TEXT_SECONDARY)
        colorbar.set_label("customers", fontsize=8, color=TEXT_SECONDARY)
        _title(ax, f"RFM segments vs {self.clustering.best_model} clusters",
               "Clusters numbered from highest to lowest average spend")
        return fig

    def _segment_category_mix(self):
        table = self.text_profile.category_mix
        fig, (ax,) = _figure(7.5, 4)
        ax.grid(False)
        ax.spines["bottom"].set_visible(False)
        cmap = LinearSegmentedColormap.from_list("seq_blue", SEQUENTIAL)
        values = table.to_numpy()
        image = ax.imshow(values, cmap=cmap, aspect="auto")
        ax.set_xticks(range(table.shape[1]), table.columns, fontsize=8, color=TEXT)
        ax.set_yticks(range(table.shape[0]), table.index, fontsize=8, color=TEXT)
        threshold = values.min() + (values.max() - values.min()) * 0.6
        for (i, j), value in np.ndenumerate(values):
            ax.text(j, i, f"{value:.1f}", ha="center", va="center", fontsize=8,
                    color=SURFACE if value > threshold else TEXT)
        colorbar = fig.colorbar(image, ax=ax, shrink=0.8)
        colorbar.outline.set_visible(False)
        colorbar.ax.tick_params(labelsize=7, colors=TEXT_SECONDARY)
        colorbar.set_label("% of units bought", fontsize=8, color=TEXT_SECONDARY)
        _title(ax, "Category mix by RFM segment",
               "Share of purchased units per category; each row sums to 100%")
        return fig

    # ----------------------------------------------------------- export_csv

    def export_csv(self):
        """Write the tables behind the charts; return {name: path}."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        tables = {
            "segment_summary": self.summary,
            "monthly_revenue": monthly_revenue(self.rfm_orders),
        }
        if self.clustering is not None:
            tables["cluster_profiles"] = self.clustering.profiles
            tables["model_comparison"] = self.clustering.comparison
        if self.text_profile is not None:
            tables["segment_category_mix"] = self.text_profile.category_mix.reset_index()
            tables["segment_distinctive_terms"] = self.text_profile.distinctive
        paths = {}
        for name, table in tables.items():
            path = self.output_dir / f"{name}.csv"
            table.to_csv(path, index=False)
            paths[name] = path
        self._record(paths)
        return paths

    # -------------------------------------------------------- write_summary

    def write_summary(self):
        """Write report_summary.txt with headline numbers and actions; return its path."""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        rfm = self.customer_rfm
        summary = self.summary.set_index("segment")
        buyers = rfm.loc[rfm["frequency"] > 0]
        months = monthly_revenue(self.rfm_orders)
        peak = months.loc[months["revenue"].idxmax()]

        lines = [
            "CUSTOMER SEGMENTATION AND RETENTION ANALYSIS - SUMMARY",
            "=" * 56,
            f"Snapshot date: {self.snapshot_date}",
            f"Customers: {len(rfm):,} ({len(buyers):,} with a delivered purchase)",
            f"Delivered orders: {len(self.rfm_orders):,}",
            f"Net product revenue: {rfm['monetary'].sum():,.2f} (shipping excluded)",
            f"Peak month: {peak['month']} ({peak['revenue']:,.2f})",
            "",
            "SEGMENTS",
            "-" * 56,
            f"{'Segment':<24}{'Customers':>10}{'% cust':>8}{'% rev':>8}",
        ]
        for segment in SEGMENT_ORDER:
            if segment in summary.index:
                row = summary.loc[segment]
                lines.append(f"{segment:<24}{int(row['customers']):>10}"
                             f"{row['pct_customers']:>8.1f}{row['pct_revenue']:>8.1f}")

        top = summary.drop(index=NO_PURCHASE, errors="ignore")["pct_revenue"].idxmax()
        largest = summary["customers"].idxmax()
        lines += [
            "",
            "KEY FINDINGS",
            "-" * 56,
            f"- {top} hold {summary.loc[top, 'pct_customers']:.1f}% of customers but "
            f"{summary.loc[top, 'pct_revenue']:.1f}% of revenue.",
            f"- The largest group is {largest} "
            f"({summary.loc[largest, 'pct_customers']:.1f}% of customers).",
        ]
        if "At Risk" in summary.index:
            lines.append(
                f"- At Risk customers ({int(summary.loc['At Risk', 'customers'])}) bought "
                f"{summary.loc['At Risk', 'mean_frequency']:.1f} times on average but last "
                f"ordered {summary.loc['At Risk', 'mean_recency_days']:.0f} days ago.")

        if self.clustering is not None:
            lines += ["", "CLUSTERING (exploratory)", "-" * 56]
            lines += [f"- {line}" for line in self.clustering.summary_lines()]
            for row in self.clustering.profiles.itertuples():
                text = (f"- Cluster {row.cluster}: {row.customers} customers "
                        f"({row.pct_customers:.1f}%), {row.pct_revenue:.1f}% of revenue")
                if hasattr(row, "dominant_segment"):
                    text += (f"; largest RFM segment: {row.dominant_segment} "
                             f"({row.dominant_segment_pct:.0f}% of the cluster)")
                lines.append(text)

        if self.text_profile is not None:
            lines += ["", "PRODUCT INTERESTS (TF-IDF on product names)", "-" * 56]
            distinct = self.text_profile.distinctive
            mix = self.text_profile.category_mix
            for segment in mix.index:
                products = (distinct.loc[distinct["segment"] == segment, "product"]
                            .dropna().drop_duplicates().head(3))
                top_category = mix.loc[segment].idxmax()
                lines.append(f"- {segment}: buys more {', '.join(products) or '-'} than "
                             f"other customers; top category {top_category} "
                             f"({mix.loc[segment, top_category]:.1f}% of units)")

        lines += ["", "SUGGESTED ACTIONS", "-" * 56]
        for segment in SEGMENT_ORDER:
            if segment in summary.index:
                lines.append(f"- {segment}: {summary.loc[segment, 'suggested_action']}")

        lines += [
            "",
            "NOTE: synthetic academic dataset. Segments, clusters and product interests",
            "are descriptive; they do not demonstrate any real-world retention or sales",
            "effect.",
        ]
        path = self.output_dir / "report_summary.txt"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self._record({"summary": path})
        return path

    def _record(self, paths):
        # Keyed by file name: a chart and its CSV may share a base name.
        self.written.update({path.name: path for path in paths.values()})

    def build(self):
        """plot() + export_csv() + write_summary(); return {file name: path}."""
        self.plot()
        self.export_csv()
        self.write_summary()
        return dict(self.written)


def output_dir(settings):
    """outputs/report next to outputs/rfm."""
    return Path(settings["paths"]["rfm_output"]).parent / "report"


def run_from_cli(context):
    """Menu option 9. Reuses clustering (option 7) and text profiles (option 8), or runs them."""
    from src.clustering import run_clustering
    from src.text_profiler import profile_segments, transactions_from_context

    clustering = getattr(context, "clustering_result", None)
    if clustering is None:
        context.output("Running clustering for the report...")
        clustering = run_clustering(context.customer_rfm, context.settings)
        context.clustering_result = clustering

    text_profile = getattr(context, "text_profile_result", None)
    if text_profile is None:
        context.output("Building product-interest profiles for the report...")
        text_profile = profile_segments(transactions_from_context(context), context.customer_rfm)
        context.text_profile_result = text_profile

    builder = ReportBuilder(
        context.customer_rfm, context.analyzer.summary(), context.rfm_orders,
        output_dir(context.settings), clustering=clustering,
        snapshot_date=context.settings["snapshot_date"], text_profile=text_profile,
    )
    written = builder.build()
    context.output(f"Report written to {builder.output_dir}:")
    for name in written:
        context.output(f"  {name}")


if __name__ == "__main__":
    from src import cli
    from src.config import load_settings

    app = cli.RFMCli(load_settings(), input_func=lambda *_: "", output=print)
    app.run_rfm()
    run_from_cli(app.context)
