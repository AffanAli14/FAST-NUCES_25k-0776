"""Tests for src/config.py."""
import json

import pytest

from src.config import DEFAULT_SETTINGS_PATH, PROJECT_ROOT, load_settings


def write(tmp_path, content):
    path = tmp_path / "settings.json"
    path.write_text(content if isinstance(content, str) else json.dumps(content), encoding="utf-8")
    return path


VALID = {
    "snapshot_date": "2026-10-01",
    "random_state": 42,
    "paths": {"raw_data": "data/raw", "rfm_output": "outputs/rfm"},
    "rfm": {"score_groups": 5, "frequency_bins": [1, 2, 3, 5, 9]},
}


def test_project_settings_load():
    settings = load_settings()
    assert DEFAULT_SETTINGS_PATH.is_file()
    assert settings["snapshot_date"] == "2026-10-01"
    assert settings["rfm"]["frequency_bins"] == [1, 2, 3, 5, 9]


def test_relative_paths_resolve_to_project_root(tmp_path):
    settings = load_settings(write(tmp_path, VALID))
    assert settings["paths"]["raw_data"] == PROJECT_ROOT / "data" / "raw"


def test_absolute_paths_are_kept(tmp_path):
    data = dict(VALID, paths={"raw_data": str(tmp_path), "rfm_output": str(tmp_path / "o")})
    assert load_settings(write(tmp_path, data))["paths"]["raw_data"] == tmp_path


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_settings(tmp_path / "nope.json")


def test_invalid_json(tmp_path):
    with pytest.raises(ValueError, match="not valid JSON"):
        load_settings(write(tmp_path, "{ not json"))


@pytest.mark.parametrize("key", ["snapshot_date", "random_state", "paths", "rfm"])
def test_missing_key(tmp_path, key):
    data = {k: v for k, v in VALID.items() if k != key}
    with pytest.raises(ValueError, match=key):
        load_settings(write(tmp_path, data))


def test_wrong_type(tmp_path):
    with pytest.raises(ValueError, match="random_state"):
        load_settings(write(tmp_path, dict(VALID, random_state="42")))


def test_bad_snapshot_date(tmp_path):
    with pytest.raises(ValueError, match="snapshot_date"):
        load_settings(write(tmp_path, dict(VALID, snapshot_date="not-a-date")))


def test_missing_path_entry(tmp_path):
    with pytest.raises(ValueError, match="rfm_output"):
        load_settings(write(tmp_path, dict(VALID, paths={"raw_data": "data/raw"})))
