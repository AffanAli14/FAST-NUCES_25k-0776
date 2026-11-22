"""Menu-driven command-line interface for the whole analysis.

Run from the project root:
    python main.py                 interactive menu
    python main.py --batch         load -> RFM -> export, then exit (for demos/CI)
    python main.py --settings X    use another settings file

Modules owned by teammates (clustering, text profiles, reporting) and the
local API plug in through one hook: a module-level function

    def run_from_cli(context: PipelineContext) -> None

If a module is not present on this branch yet, its menu entry says so
instead of failing. See docs/PROJECT_PLAN.md §5.
"""
import argparse
import importlib
import importlib.util
import sys
from dataclasses import dataclass

import pandas as pd

from src.config import load_settings
from src.data_loader import DataLoader
from src.rfm_analysis import SEGMENT_ORDER, RFMAnalyzer

# key -> (module, menu label, owner)
OPTIONAL_STEPS = {
    "clustering": ("src.clustering", "Clustering comparison (K-Means vs Agglomerative)", "Abdur Rafay Ahmed"),
    "text": ("src.text_profiler", "Product-interest profiles (TF-IDF)", "Affan Ali"),
    "report": ("src.reporting", "Charts and report export", "Abdur Rafay Ahmed"),
    "api": ("src.api", "Start local results API", "Muhammad Osman Abbasi"),
}

# Errors we expect from bad input/files: reported, then the menu continues.
USER_ERRORS = (FileNotFoundError, ValueError, KeyError, RuntimeError)

TOP_N = 10


@dataclass
class PipelineContext:
    """Shared state handed to every pipeline step and optional module."""
    settings: dict
    data: dict = None             # raw tables from load_project_data
    rfm_orders: pd.DataFrame = None
    analyzer: RFMAnalyzer = None
    output: callable = print
    loader: DataLoader = None     # cleaned customers, joined transactions
    clustering_result: object = None   # cached by clustering, reused by the report
    text_profile_result: object = None # cached by text profiles, reused by the report

    @property
    def customer_rfm(self):
        """One row per customer (docs/RFM_SPEC.md §5), or None before RFM runs."""
        return None if self.analyzer is None else self.analyzer.customer_metrics


class RFMCli:
    """Interactive menu. input_func/output are injectable for testing."""

    def __init__(self, settings, input_func=input, output=print):
        self.context = PipelineContext(settings=settings, output=output)
        self._input = input_func
        self._out = output
        self.menu = [
            ("1", "Load and validate data", self.load_data),
            ("2", "Run RFM analysis", self.run_rfm),
            ("3", "Show segment summary", self.show_summary),
            ("4", "Look up a customer", self.lookup_customer),
            ("5", "List customers in a segment", self.list_segment),
            ("6", "Export RFM results", self.export_results),
        ]
        self._optional_numbers = dict(zip(("7", "8", "9", "10"), OPTIONAL_STEPS))
        for number, key in self._optional_numbers.items():
            label = OPTIONAL_STEPS[key][1]
            self.menu.append((number, label, lambda key=key: self.run_optional(key)))
        self._actions = {number: action for number, _, action in self.menu}

    # ------------------------------------------------------------------ loop

    def run(self):
        self._out("Customer Segmentation and Retention Analysis (RFM)")
        while True:
            self._show_menu()
            try:
                choice = self._input("Choose an option: ").strip()
            except (EOFError, KeyboardInterrupt):
                self._out("\nGoodbye.")
                return
            if choice in ("0", "q", "quit", "exit"):
                self._out("Goodbye.")
                return
            action = self._actions.get(choice)
            if action is None:
                self._out(f"Invalid choice: {choice!r}")
                continue
            try:
                action()
            except USER_ERRORS as error:
                self._out(f"Error: {error}")
            except (EOFError, KeyboardInterrupt):
                self._out("\nCancelled.")

    def _show_menu(self):
        self._out("")
        for number, label, _ in self.menu:
            note = ""
            key = self._optional_numbers.get(number)
            if key and not module_available(OPTIONAL_STEPS[key][0]):
                note = "  (not available yet)"
            self._out(f"{number:>3}. {label}{note}")
        self._out("  0. Exit")

    # --------------------------------------------------------------- actions

    def load_data(self):
        ctx = self.context
        loader = DataLoader(ctx.settings["paths"]["raw_data"],
                            snapshot_date=ctx.settings["snapshot_date"]).run()
        ctx.loader = loader
        ctx.data = loader.tables
        ctx.rfm_orders = loader.rfm_orders
        ctx.analyzer = None           # data changed: previous results are stale
        ctx.clustering_result = None
        ctx.text_profile_result = None
        self._out("Data loaded and validated:")
        for name, table in ctx.data.items():
            self._out(f"  {name:<12} {len(table):>6} raw rows")
        self._out(f"  duplicate order rows removed: {loader.report['duplicate_order_rows_removed']}")
        fixes = loader.report["customer_cleaning"]
        self._out(f"  customers cleaned: {fixes['cities_fixed']} city names, "
                  f"{fixes['genders_filled']} genders, {fixes['ages_filled']} ages filled")
        self._out(f"  qualifying (delivered) orders: {len(ctx.rfm_orders)}")

    def run_rfm(self):
        ctx = self.context
        self._ensure_data()
        ctx.analyzer = RFMAnalyzer.from_settings(ctx.settings)
        ctx.clustering_result = None  # built on the previous RFM run
        ctx.text_profile_result = None
        result = ctx.analyzer.run(ctx.rfm_orders, ctx.data["customers"])
        buyers = int((result["frequency"] > 0).sum())
        self._out(
            f"RFM complete: {len(result)} customers scored "
            f"({buyers} with a qualifying purchase), snapshot {ctx.settings['snapshot_date']}."
        )

    def show_summary(self):
        summary = self._ensure_rfm().summary()
        table = summary[["segment", "customers", "pct_customers", "revenue", "pct_revenue",
                         "mean_recency_days", "mean_frequency", "mean_monetary"]]
        table = table.rename(columns={
            "pct_customers": "% cust", "pct_revenue": "% rev",
            "mean_recency_days": "avg R (days)", "mean_frequency": "avg F",
            "mean_monetary": "avg M",
        })
        self._out(table.to_string(index=False, na_rep="-"))
        self._out("\nSuggested actions:")
        for segment, action in zip(summary["segment"], summary["suggested_action"]):
            self._out(f"  {segment:<24} {action}")

    def lookup_customer(self):
        analyzer = self._ensure_rfm()
        customer_id = self._input("Customer ID (e.g. C00042): ").strip().upper()
        row = analyzer.get_customer(customer_id)
        for field, value in row.items():
            if pd.isna(value):
                value = "-"
            elif field == "last_order_date":
                value = value.strftime("%Y-%m-%d")
            self._out(f"  {field:<16} {value}")

    def list_segment(self):
        table = self._ensure_rfm().customer_metrics
        for number, name in enumerate(SEGMENT_ORDER, start=1):
            self._out(f"  {number}. {name}")
        choice = self._input("Segment number: ").strip()
        if not choice.isdigit() or not 1 <= int(choice) <= len(SEGMENT_ORDER):
            raise ValueError(f"Choose a segment number from 1 to {len(SEGMENT_ORDER)}")
        segment = SEGMENT_ORDER[int(choice) - 1]

        members = table.loc[table["segment"] == segment]
        top = members.sort_values(["monetary", "customer_id"], ascending=[False, True]).head(TOP_N)
        self._out(f"{segment}: {len(members)} customers. Top {len(top)} by monetary value:")
        if not top.empty:
            columns = ["customer_id", "recency_days", "frequency", "monetary", "rfm_code"]
            self._out(top[columns].to_string(index=False, na_rep="-"))

    def export_results(self):
        paths = self._ensure_rfm().export(self.context.settings["paths"]["rfm_output"])
        for label, path in paths.items():
            self._out(f"Wrote {label}: {path}")

    def run_optional(self, key):
        module_name, label, owner = OPTIONAL_STEPS[key]
        if not module_available(module_name):
            self._out(f"{label}: not available on this branch yet "
                      f"({module_name}, owner: {owner}).")
            return
        self._ensure_rfm()
        try:
            module = importlib.import_module(module_name)
        except ImportError as error:  # e.g. a dependency of the module is missing
            raise RuntimeError(f"{module_name} could not be loaded: {error}") from error
        entry = getattr(module, "run_from_cli", None)
        if entry is None:
            raise RuntimeError(f"{module_name} has no run_from_cli(context) function")
        entry(self.context)

    # --------------------------------------------------------------- helpers

    def _ensure_data(self):
        if self.context.rfm_orders is None:
            self.load_data()

    def _ensure_rfm(self):
        if self.context.analyzer is None:
            self.run_rfm()
        return self.context.analyzer


def module_available(module_name):
    """True if the module can be imported (without importing it)."""
    try:
        return importlib.util.find_spec(module_name) is not None
    except ModuleNotFoundError:
        return False


def run_batch(settings, output=print):
    """Non-interactive run: load -> RFM -> export -> print summary."""
    cli = RFMCli(settings, input_func=_no_input, output=output)
    cli.load_data()
    cli.run_rfm()
    cli.export_results()
    cli.show_summary()


def _no_input(prompt=""):
    raise EOFError("No interactive input in batch mode")


def main(argv=None):
    parser = argparse.ArgumentParser(description="RFM customer segmentation")
    parser.add_argument("--settings", help="path to a settings JSON file "
                        "(default: config/settings.json)")
    parser.add_argument("--batch", action="store_true",
                        help="run load -> RFM -> export without the menu")
    args = parser.parse_args(argv)

    try:
        settings = load_settings(args.settings)
        if args.batch:
            run_batch(settings)
        else:
            RFMCli(settings).run()
    except USER_ERRORS as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
