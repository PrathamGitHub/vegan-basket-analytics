"""Integration tests against the live Google Sheet."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pytest

from pipelines.config import get_settings
from pipelines.constants import (
    RAW_TABLE_CUSTOMER_RATES,
    RAW_TABLE_TRANSACTIONS,
    RAW_TABLE_VENDOR_RATES,
)
from pipelines.ingest import run_ingestion


def _credentials_available() -> bool:
    settings = get_settings()
    credentials = settings.google_service_account_file
    return credentials.exists() and credentials.stat().st_size > 0


pytestmark = pytest.mark.integration


@pytest.mark.skipif(
    not _credentials_available(), reason="Google service account credentials not configured"
)
def test_live_ingestion_loads_raw_tables(tmp_path: Path) -> None:
    settings = get_settings()
    data_dir = tmp_path / "data"
    duckdb_path = data_dir / "warehouse.duckdb"
    test_settings = settings.__class__(
        app_env=settings.app_env,
        log_level=settings.log_level,
        log_format=settings.log_format,
        timezone=settings.timezone,
        data_dir=data_dir,
        duckdb_path=duckdb_path,
        dbt_project_dir=settings.dbt_project_dir,
        dbt_profiles_dir=settings.dbt_profiles_dir,
        rill_project_dir=settings.rill_project_dir,
        google_sheet_id=settings.google_sheet_id,
        google_service_account_file=settings.google_service_account_file,
        dlt_pipeline_name=f"{settings.dlt_pipeline_name}_integration",
        dlt_dataset_name=settings.dlt_dataset_name,
        rill_port=settings.rill_port,
    )
    test_settings.ensure_directories()

    summary = run_ingestion(settings=test_settings, load_id="integration-load")

    assert summary.status == "success"
    assert summary.total_duration_ms >= 0

    conn = duckdb.connect(str(test_settings.duckdb_path))
    try:
        for table in (RAW_TABLE_TRANSACTIONS, RAW_TABLE_VENDOR_RATES, RAW_TABLE_CUSTOMER_RATES):
            count = conn.execute(f"SELECT COUNT(*) FROM raw.{table}").fetchone()[0]
            assert count >= 0
    finally:
        conn.close()

    table_names = {table.table_name for table in summary.tables}
    assert table_names == {RAW_TABLE_TRANSACTIONS, RAW_TABLE_VENDOR_RATES, RAW_TABLE_CUSTOMER_RATES}
