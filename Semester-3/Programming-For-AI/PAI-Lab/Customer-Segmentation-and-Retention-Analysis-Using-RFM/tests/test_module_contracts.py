"""Contract checks for modules that plug into the CLI (docs/PROJECT_PLAN.md §5.1).

Each module listed in src.cli.OPTIONAL_STEPS must expose a module-level
run_from_cli(context). Modules not yet on this branch are skipped, so these
tests start checking teammates' code automatically once branches are merged.
"""
import importlib
import inspect

import pytest

from src.cli import OPTIONAL_STEPS, module_available


@pytest.mark.parametrize("key", sorted(OPTIONAL_STEPS))
def test_plugged_module_exposes_run_from_cli(key):
    module_name, _, owner = OPTIONAL_STEPS[key]
    if not module_available(module_name):
        pytest.skip(f"{module_name} not on this branch yet (owner: {owner})")

    module = importlib.import_module(module_name)
    entry = getattr(module, "run_from_cli", None)
    assert callable(entry), f"{module_name} must define run_from_cli(context)"
    params = list(inspect.signature(entry).parameters)
    assert len(params) == 1, f"{module_name}.run_from_cli must take exactly one argument (context)"
