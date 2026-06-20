"""Environment-backed configuration for Vegan Basket Analytics."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _env(key: str, default: str | None = None) -> str:
    value = os.getenv(key, default)
    if value is None:
        msg = f"Required environment variable {key!r} is not set"
        raise ValueError(msg)
    return value


def _path(key: str, default: str) -> Path:
    return Path(_env(key, default)).expanduser().resolve()


@dataclass(frozen=True, slots=True)
class Settings:
    """Runtime settings loaded from environment variables."""

    app_env: str
    log_level: str
    log_format: str
    timezone: str
    data_dir: Path
    duckdb_path: Path
    dbt_project_dir: Path
    dbt_profiles_dir: Path
    rill_project_dir: Path
    google_sheet_id: str
    google_service_account_file: Path
    dlt_pipeline_name: str
    dlt_dataset_name: str
    rill_port: int

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            app_env=_env("APP_ENV", "local"),
            log_level=_env("LOG_LEVEL", "INFO").upper(),
            log_format=_env("LOG_FORMAT", "console"),
            timezone=_env("TIMEZONE", "Asia/Kolkata"),
            data_dir=_path("DATA_DIR", "./data"),
            duckdb_path=_path("DUCKDB_PATH", "./data/warehouse.duckdb"),
            dbt_project_dir=_path("DBT_PROJECT_DIR", "./dbt"),
            dbt_profiles_dir=_path("DBT_PROFILES_DIR", "./dbt"),
            rill_project_dir=_path("RILL_PROJECT_DIR", "./rill"),
            google_sheet_id=_env(
                "GOOGLE_SHEET_ID",
                "1hY17FV_LLYVDLe1zKAaVVV4GkyIrZ1GXMbeeL65mLRI",
            ),
            google_service_account_file=_path(
                "GOOGLE_SERVICE_ACCOUNT_FILE",
                "./credentials/service-account.json",
            ),
            dlt_pipeline_name=_env("DLT_PIPELINE_NAME", "vegan_basket"),
            dlt_dataset_name=_env("DLT_DATASET_NAME", "raw"),
            rill_port=int(_env("RILL_PORT", "9009")),
        )

    def ensure_directories(self) -> None:
        """Create required local directories if they do not exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.duckdb_path.parent.mkdir(parents=True, exist_ok=True)


def get_settings() -> Settings:
    """Return cached-friendly settings instance."""
    return Settings.from_env()
