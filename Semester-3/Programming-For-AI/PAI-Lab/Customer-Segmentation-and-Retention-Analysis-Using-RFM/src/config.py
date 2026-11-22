"""Load and validate project settings from config/settings.json.

Paths in the settings file are relative to the project root, so the
project works no matter which folder a script is launched from.
"""
import json
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SETTINGS_PATH = PROJECT_ROOT / "config" / "settings.json"

REQUIRED_KEYS = {
    "snapshot_date": str,
    "random_state": int,
    "paths": dict,
    "rfm": dict,
}
REQUIRED_PATHS = ("raw_data", "rfm_output")


def load_settings(path=None):
    """Return the settings dict with every path resolved to an absolute Path.

    Raises FileNotFoundError if the file is missing and ValueError if it is
    not valid JSON or a required setting is missing / has the wrong type.
    """
    settings_path = Path(path) if path is not None else DEFAULT_SETTINGS_PATH

    if not settings_path.is_file():
        raise FileNotFoundError(f"Settings file not found: {settings_path}")

    try:
        with open(settings_path, encoding="utf-8") as handle:
            settings = json.load(handle)
    except json.JSONDecodeError as error:
        raise ValueError(f"Settings file is not valid JSON: {error}") from error

    for key, expected_type in REQUIRED_KEYS.items():
        if key not in settings:
            raise ValueError(f"Missing setting: '{key}'")
        if not isinstance(settings[key], expected_type):
            raise ValueError(
                f"Setting '{key}' must be {expected_type.__name__}"
            )

    try:
        pd.Timestamp(settings["snapshot_date"])
    except ValueError as error:
        raise ValueError(
            f"Invalid snapshot_date: {settings['snapshot_date']!r}"
        ) from error

    missing_paths = [name for name in REQUIRED_PATHS if name not in settings["paths"]]
    if missing_paths:
        raise ValueError(f"Missing path settings: {missing_paths}")

    settings["paths"] = {
        name: _resolve(value) for name, value in settings["paths"].items()
    }
    return settings


def _resolve(value):
    path = Path(value)
    return path if path.is_absolute() else PROJECT_ROOT / path
