"""Local, read-only results API (Flask). Serves the exported RFM results.

Reads outputs/rfm/customer_rfm.csv and segment_summary.csv (written by
RFMAnalyzer.export / `python main.py --batch`). It never changes data.
Binds to 127.0.0.1 only, so it is reachable from this computer only.

Endpoints (GET only, JSON):
    /health                          status + whether results are available
    /summary                         totals and the per-segment summary table
    /segments                        segment names, sizes, suggested actions
    /segments/<name>/customers       customers in a segment, highest spend first
                                     (?limit=50&offset=0; name or slug, e.g. at-risk)
    /customers/<customer_id>         one customer's RFM row

Run:  python -m src.api        or menu option 10 in `python main.py`.
If Flask is not installed, the CLI menu (options 3-6) shows the same results.
"""
import json
from pathlib import Path

import pandas as pd

try:
    from flask import Flask, abort, jsonify, request
    from werkzeug.exceptions import HTTPException
except ImportError:  # CLI fallback: the rest of the project works without Flask
    Flask = None

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5000
DEFAULT_LIMIT = 50
MAX_LIMIT = 500
INT_COLUMNS = ["recency_days", "frequency", "r_score", "f_score", "m_score", "rfm_total"]


class ResultsStore:
    """Loads the exported CSVs once and answers queries on them."""

    def __init__(self, output_dir):
        self.output_dir = Path(output_dir)
        self.customers = None
        self.summary = None
        customers_path = self.output_dir / "customer_rfm.csv"
        summary_path = self.output_dir / "segment_summary.csv"
        if customers_path.is_file() and summary_path.is_file():
            # Nullable integers keep 426 as 426 (not 426.0) and blanks as null.
            dtypes = {"customer_id": str, "rfm_code": str, "segment": str}
            dtypes.update({col: "Int64" for col in INT_COLUMNS})
            self.customers = pd.read_csv(customers_path, dtype=dtypes)
            self.summary = pd.read_csv(summary_path)

    @property
    def available(self):
        return self.customers is not None

    def segment_name(self, name_or_slug):
        """Match 'At Risk', 'at risk' or 'at-risk' to the stored segment name."""
        wanted = slug(name_or_slug)
        for name in self.summary["segment"]:
            if slug(name) == wanted:
                return name
        return None


def slug(name):
    return "-".join(str(name).lower().split()).replace("_", "-")


def records(frame):
    """DataFrame -> list of dicts with JSON-safe values (NaN -> null)."""
    return json.loads(frame.to_json(orient="records"))


def create_app(output_dir):
    """Build the Flask app for the results in output_dir."""
    if Flask is None:
        raise RuntimeError(
            "Flask is not installed, so the API is unavailable. "
            "Use the CLI menu (python main.py, options 3-6) instead."
        )

    app = Flask(__name__)
    app.json.sort_keys = False
    store = ResultsStore(output_dir)
    app.config["RESULTS_STORE"] = store

    def error(status, message):
        return jsonify({"error": message, "status": status}), status

    @app.before_request
    def require_results():
        if request.endpoint not in ("health", None) and not store.available:
            return error(503, f"No RFM results in {store.output_dir}. "
                              "Run `python main.py --batch` first.")
        return None

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return error(exc.code, exc.description)

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "results_available": store.available})

    @app.get("/summary")
    def summary():
        table = store.summary
        customers = store.customers
        return jsonify({
            "total_customers": int(len(customers)),
            "customers_with_purchase": int((customers["frequency"] > 0).sum()),
            "total_revenue": round(float(customers["monetary"].sum()), 2),
            "segments": records(table),
        })

    @app.get("/segments")
    def segments():
        table = store.summary[["segment", "customers", "pct_customers", "suggested_action"]]
        listing = records(table)
        for row in listing:
            row["slug"] = slug(row["segment"])
        return jsonify(listing)

    @app.get("/segments/<name>/customers")
    def segment_customers(name):
        segment = store.segment_name(name)
        if segment is None:
            return error(404, f"Unknown segment: {name}")
        limit = _int_arg("limit", DEFAULT_LIMIT, 1, MAX_LIMIT)
        offset = _int_arg("offset", 0, 0)

        members = store.customers.loc[store.customers["segment"] == segment]
        members = members.sort_values(["monetary", "customer_id"], ascending=[False, True])
        page = members.iloc[offset:offset + limit]
        return jsonify({
            "segment": segment,
            "total": int(len(members)),
            "limit": limit,
            "offset": offset,
            "customers": records(page),
        })

    @app.get("/customers/<customer_id>")
    def customer(customer_id):
        match = store.customers.loc[store.customers["customer_id"] == customer_id.upper()]
        if match.empty:
            return error(404, f"Unknown customer ID: {customer_id}")
        return jsonify(records(match)[0])

    return app


def _int_arg(name, default, low, high=None):
    """Read an integer query parameter, or abort with 400 if it is invalid."""
    raw = request.args.get(name)
    if raw is None:
        return default
    if not raw.isdigit():
        abort(400, f"'{name}' must be a whole number")
    value = int(raw)
    if value < low:
        abort(400, f"'{name}' must be at least {low}")
    if high is not None and value > high:
        abort(400, f"'{name}' must be at most {high}")
    return value


def serve(settings, output=print):
    """Start the API on localhost; blocks until Ctrl+C."""
    api = settings.get("api", {})
    host = api.get("host", DEFAULT_HOST)
    port = int(api.get("port", DEFAULT_PORT))
    app = create_app(settings["paths"]["rfm_output"])
    output(f"Results API running at http://{host}:{port}/  (Ctrl+C to stop)")
    output("Try: /health  /summary  /segments  /segments/at-risk/customers  /customers/C00009")
    app.run(host=host, port=port, debug=False, use_reloader=False)
    output("API stopped.")


def run_from_cli(context):
    """Menu option 10: export current results, then serve them."""
    context.analyzer.export(context.settings["paths"]["rfm_output"])
    serve(context.settings, output=context.output)


if __name__ == "__main__":
    from src.config import load_settings
    serve(load_settings())
