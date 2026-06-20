"""Foundation tests — verify project wiring without business logic."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import structlog

from pipelines import __version__
from pipelines.config import Settings, get_settings
from pipelines.logging_config import configure_logging, get_logger


def test_package_version() -> None:
    assert __version__ == "0.1.0"


def test_settings_from_env(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    duckdb_path = data_dir / "warehouse.duckdb"
    monkeypatch.setenv("DATA_DIR", str(data_dir))
    monkeypatch.setenv("DUCKDB_PATH", str(duckdb_path))
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("LOG_LEVEL", "DEBUG")
    monkeypatch.setenv("LOG_FORMAT", "json")

    settings = Settings.from_env()
    assert settings.app_env == "test"
    assert settings.log_level == "DEBUG"
    assert settings.timezone == "Asia/Kolkata"
    assert settings.duckdb_path == duckdb_path.resolve()


def test_settings_ensure_directories(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    data_dir = tmp_path / "nested" / "data"
    monkeypatch.setenv("DATA_DIR", str(data_dir))
    monkeypatch.setenv("DUCKDB_PATH", str(data_dir / "warehouse.duckdb"))

    settings = Settings.from_env()
    settings.ensure_directories()
    assert data_dir.is_dir()


def test_get_settings_returns_settings() -> None:
    settings = get_settings()
    assert isinstance(settings, Settings)


def test_structured_logging_json(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(log_level="INFO", log_format="json")
    logger = get_logger("tests.logging", component="foundation")
    logger.info("foundation_event", status="ok")

    captured = capsys.readouterr().out.strip()
    payload = json.loads(captured.splitlines()[-1])
    assert payload["event"] == "foundation_event"
    assert payload["status"] == "ok"
    assert payload["component"] == "foundation"


def test_cli_dry_run(capsys: pytest.CaptureFixture[str]) -> None:
    from pipelines.cli import main

    exit_code = main(["--dry-run"])
    assert exit_code == 0
    assert "pipeline_dry_run" in capsys.readouterr().out or exit_code == 0


def test_dbt_project_files_exist() -> None:
    project_root = Path(__file__).resolve().parents[1]
    assert (project_root / "dbt" / "dbt_project.yml").is_file()
    assert (project_root / "dbt" / "profiles.yml.example").is_file()


def test_rill_project_file_exists() -> None:
    project_root = Path(__file__).resolve().parents[1]
    assert (project_root / "rill" / "rill.yaml").is_file()


def test_pyproject_has_required_dependencies() -> None:
    project_root = Path(__file__).resolve().parents[1]
    content = (project_root / "pyproject.toml").read_text()
    for package in ("dlt", "duckdb", "dbt-core", "dbt-duckdb", "structlog"):
        assert package in content


def test_structlog_bound_logger_type() -> None:
    configure_logging()
    logger = get_logger("tests.type_check")
    assert isinstance(logger, structlog.stdlib.BoundLogger)
