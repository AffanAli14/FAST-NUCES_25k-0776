"""Tests for the menu CLI (src/cli.py), driven with scripted input.

Uses the tiny_project fixture (conftest.py). Expected delivered results:
C1 2 orders, 115.00, last 2026-09-20 (R=11); C2 1 order, 18.00 (R=306);
C3 no qualifying purchase.
"""
import json
import sys
import types

import pandas as pd
import pytest

from src import cli
from src.config import load_settings
from src.rfm_analysis import NO_PURCHASE, SEGMENT_ORDER


def run_menu(settings_path, *choices):
    """Run the menu with the given answers; return everything it printed."""
    answers = iter(choices)
    printed = []

    def fake_input(prompt=""):
        printed.append(prompt)
        try:
            return next(answers)
        except StopIteration:
            raise EOFError

    app = cli.RFMCli(load_settings(settings_path), input_func=fake_input, output=printed.append)
    app.run()
    return "\n".join(str(line) for line in printed), app


def test_full_flow(tiny_project):
    text, app = run_menu(tiny_project, "1", "2", "3", "0")
    # ORD-1, ORD-2 (C1) + ORD-3 (C2, duplicate row removed); C3's orders are not delivered
    assert "qualifying (delivered) orders: 3" in text
    orders_line = next(line for line in text.splitlines() if line.strip().startswith("orders "))
    assert orders_line.split()[1:] == ["6", "raw", "rows"]   # duplicate still present in raw
    assert "RFM complete: 3 customers scored (2 with a qualifying purchase)" in text
    for segment in SEGMENT_ORDER:
        assert segment in text
    assert text.rstrip().endswith("Goodbye.")
    assert len(app.context.customer_rfm) == 3


def test_summary_runs_prerequisites_automatically(tiny_project):
    text, _ = run_menu(tiny_project, "3", "0")
    assert "Data loaded and validated" in text
    assert "RFM complete" in text
    assert "Suggested actions:" in text


def test_customer_lookup_is_case_insensitive(tiny_project):
    text, _ = run_menu(tiny_project, "4", "c1", "0")
    assert "recency_days     11" in text
    assert "frequency        2" in text
    assert "monetary         115.0" in text
    assert "last_order_date  2026-09-20" in text


def test_lookup_no_purchase_customer_shows_dashes(tiny_project):
    text, _ = run_menu(tiny_project, "4", "C3", "0")
    assert f"segment          {NO_PURCHASE}" in text
    assert "recency_days     -" in text


def test_unknown_customer_reports_error_and_continues(tiny_project):
    text, _ = run_menu(tiny_project, "4", "C999", "3", "0")
    assert "Error:" in text and "Unknown customer ID: C999" in text
    assert "Suggested actions:" in text          # menu kept working afterwards


def test_list_segment(tiny_project):
    number = str(SEGMENT_ORDER.index(NO_PURCHASE) + 1)
    text, _ = run_menu(tiny_project, "5", number, "0")
    assert f"{NO_PURCHASE}: 1 customers" in text
    assert "C3" in text


@pytest.mark.parametrize("answer", ["0", "99", "abc"])
def test_list_segment_rejects_bad_number(tiny_project, answer):
    text, _ = run_menu(tiny_project, "5", answer, "0")
    assert "Error: Choose a segment number" in text


def test_export(tiny_project):
    text, app = run_menu(tiny_project, "6", "0")
    out_dir = app.context.settings["paths"]["rfm_output"]
    customers = pd.read_csv(out_dir / "customer_rfm.csv")
    assert len(customers) == 3
    assert (out_dir / "segment_summary.csv").is_file()
    assert "Wrote customers" in text


def test_invalid_choice(tiny_project):
    text, _ = run_menu(tiny_project, "x", "0")
    assert "Invalid choice: 'x'" in text


def test_end_of_input_exits_cleanly(tiny_project):
    text, _ = run_menu(tiny_project)            # no answers -> EOF at first prompt
    assert "Goodbye." in text


def test_missing_data_folder_is_reported(tiny_project, tmp_path):
    settings = json.loads(tiny_project.read_text(encoding="utf-8"))
    settings["paths"]["raw_data"] = str(tmp_path / "nowhere")
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(settings), encoding="utf-8")

    text, _ = run_menu(bad, "1", "0")
    assert "Error: Raw data folder not found" in text


def test_reloading_data_clears_old_rfm_results(tiny_project):
    _, app = run_menu(tiny_project, "2", "1", "0")
    assert app.context.analyzer is None


# --------------------------------------------------------- optional modules

def test_missing_optional_module_is_reported(tiny_project, monkeypatch):
    monkeypatch.setitem(cli.OPTIONAL_STEPS, "clustering",
                        ("src.module_that_does_not_exist", "Clustering", "Abdul Rafay"))
    text, _ = run_menu(tiny_project, "7", "0")
    assert "(not available yet)" in text
    assert "not available on this branch yet" in text
    assert "Abdul Rafay" in text


def test_optional_module_receives_context(tiny_project, monkeypatch):
    calls = []
    fake = types.ModuleType("fake_teammate_module")
    fake.run_from_cli = lambda context: calls.append(context)
    fake.__spec__ = types.SimpleNamespace(name="fake_teammate_module")
    monkeypatch.setitem(sys.modules, "fake_teammate_module", fake)
    monkeypatch.setattr(cli, "module_available", lambda name: True)
    monkeypatch.setitem(cli.OPTIONAL_STEPS, "text",
                        ("fake_teammate_module", "Text profiles", "Affan Ali"))

    run_menu(tiny_project, "8", "0")
    assert len(calls) == 1
    context = calls[0]
    assert set(context.data) == {"customers", "orders", "order_items", "products"}
    assert len(context.customer_rfm) == 3                 # RFM ran before the hook


def test_optional_module_without_hook_is_an_error(tiny_project, monkeypatch):
    fake = types.ModuleType("fake_no_hook")
    monkeypatch.setitem(sys.modules, "fake_no_hook", fake)
    monkeypatch.setattr(cli, "module_available", lambda name: True)
    monkeypatch.setitem(cli.OPTIONAL_STEPS, "report", ("fake_no_hook", "Report", "Abdul Rafay"))

    text, _ = run_menu(tiny_project, "9", "0")
    assert "Error: fake_no_hook has no run_from_cli(context) function" in text


# ------------------------------------------------------------------- main()

def test_batch_mode(tiny_project, capsys):
    assert cli.main(["--settings", str(tiny_project), "--batch"]) == 0
    out = capsys.readouterr().out
    assert "RFM complete" in out and "Wrote summary" in out
    out_dir = load_settings(tiny_project)["paths"]["rfm_output"]
    assert (out_dir / "customer_rfm.csv").is_file()


def test_main_with_missing_settings_returns_1(tmp_path, capsys):
    assert cli.main(["--settings", str(tmp_path / "missing.json"), "--batch"]) == 1
    assert "Settings file not found" in capsys.readouterr().err


def test_load_reports_cleaning_and_exposes_loader(tiny_project):
    text, app = run_menu(tiny_project, "1", "0")
    assert "duplicate order rows removed: 1" in text
    assert "customers cleaned: 1 city names, 1 genders, 1 ages filled" in text
    assert app.context.loader.transactions is not None
    assert app.context.data["customers"].loc[2, "city"] == "DUBAI "     # raw contract kept


@pytest.mark.parametrize("step", ["1", "2"])
def test_reload_or_rerun_clears_cached_clustering(tiny_project, step):
    answers = iter([step, "0"])
    app = cli.RFMCli(load_settings(tiny_project), input_func=lambda _="": next(answers),
                     output=lambda *_: None)
    app.run_rfm()
    app.context.clustering_result = object()     # pretend option 7 ran
    app.run()
    assert app.context.clustering_result is None
