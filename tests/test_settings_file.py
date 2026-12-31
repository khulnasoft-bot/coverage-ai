import os
from pathlib import Path

import pytest

from coveragent.settings.config_loader import (
    SettingsValidationError,
    find_user_settings_file,
    get_environment_overrides,
    load_settings_data,
)


def test_load_settings_data(tmp_path):
    settings_file = tmp_path / "coveragent.toml"
    settings_file.write_text(
        '[default]\nmodel = "test-model"\ndesired_coverage = 85\n'
        'coverage_type = "lcov"\n'
    )

    assert load_settings_data(str(settings_file)) == {
        "model": "test-model",
        "desired_coverage": 85,
        "coverage_type": "lcov",
    }


def test_load_settings_data_rejects_unknown_setting(tmp_path):
    settings_file = tmp_path / ".coveragent.toml"
    settings_file.write_text("[default]\nnot_a_setting = true\n")

    with pytest.raises(SettingsValidationError, match="unknown setting"):
        load_settings_data(str(settings_file))


def test_load_settings_data_rejects_invalid_type(tmp_path):
    settings_file = tmp_path / "coveragent.toml"
    settings_file.write_text("[default]\ndesired_coverage = \"high\"\n")

    with pytest.raises(SettingsValidationError, match="must be an integer"):
        load_settings_data(str(settings_file))


def test_find_user_settings_file(monkeypatch, tmp_path):
    settings_file = tmp_path / ".coveragent.toml"
    settings_file.write_text("[default]\n")

    monkeypatch.delenv("COVERAGENT_SETTINGS_FILE", raising=False)
    assert find_user_settings_file(str(tmp_path)) == str(settings_file)


def test_environment_overrides(monkeypatch):
    monkeypatch.setenv("COVERAGENT_MODEL", "env-model")
    monkeypatch.setenv("COVERAGENT_DESIRED_COVERAGE", "90")
    monkeypatch.setenv("COVERAGENT_STRICT_COVERAGE", "true")
    monkeypatch.setenv("LOG_DB_PATH", "/tmp/coveragent.db")

    overrides = get_environment_overrides()

    assert overrides["model"] == "env-model"
    assert overrides["desired_coverage"] == 90
    assert overrides["strict_coverage"] is True
    assert overrides["log_db_path"] == "/tmp/coveragent.db"


def test_load_settings_data_accepts_data_sources(tmp_path):
    settings_file = tmp_path / "coveragent.toml"
    settings_file.write_text(
        "[default]\n"
        'model = "test-model"\n'
        "[[default.data_sources]]\n"
        'name = "orders-api"\n'
        'type = "http"\n'
        'url = "https://example.test/orders"\n'
    )

    settings = load_settings_data(str(settings_file))
    assert settings["data_sources"][0]["name"] == "orders-api"
    assert settings["data_sources"][0]["type"] == "http"
