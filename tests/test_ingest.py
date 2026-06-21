"""Unit tests for ingestion orchestration."""

from __future__ import annotations

import duckdb
import pytest

from pipelines.config import Settings
from pipelines.constants import (
    RAW_TABLE_CUSTOMER_RATES,
    RAW_TABLE_TRANSACTIONS,
    RAW_TABLE_VENDOR_RATES,
    SHEET_TAB_CUSTOMER_RATES,
    SHEET_TAB_TRANSACTION_LOG,
    SHEET_TAB_VENDOR_RATES,
)
from pipelines.ingest import run_ingestion
from pipelines.sheets import InMemorySheetsClient
from pipelines.snapshot import SNAPSHOT_TABLE


@pytest.fixture
def settings(tmp_path) -> Settings:
    data_dir = tmp_path / "data"
    return Settings(
        app_env="test",
        log_level="INFO",
        log_format="console",
        timezone="Asia/Kolkata",
        data_dir=data_dir,
        duckdb_path=data_dir / "warehouse.duckdb",
        dbt_project_dir=tmp_path / "dbt",
        dbt_profiles_dir=tmp_path / "dbt",
        rill_project_dir=tmp_path / "rill",
        google_sheet_id="test-sheet-id",
        google_service_account_file=tmp_path / "credentials.json",
        dlt_pipeline_name="vegan_basket_test",
        dlt_dataset_name="raw",
        rill_port=9009,
    )


@pytest.fixture
def sheets_client() -> InMemorySheetsClient:
    return InMemorySheetsClient(
        {
            SHEET_TAB_TRANSACTION_LOG: [
                [
                    "Timestamp",
                    "Transaction Date (if not same as today)",
                    "Transaction Type",
                    "Vendor Name",
                    "Customer Name",
                    "Payment (Rs)",
                    "Payment Mode",
                    "Mushroom Bulk Qty (kg)",
                    "Mushroom Pannet Qty (kg)",
                    "Mushroom B Grade Qty (kg)",
                    "Baby Corn Qty (kg)",
                    "Lahsun Qty (kg)",
                    "Remarks",
                ],
                [
                    "20/06/2026 12:24:08",
                    "18/06/2026",
                    "Purchase (Vendor)",
                    "Mane Transport",
                    "",
                    "1,000.00",
                    "Cash",
                    "2.00",
                    "",
                    "1.00",
                    "",
                    "",
                    "note",
                ],
            ],
            SHEET_TAB_VENDOR_RATES: [
                [
                    "Effective From Date",
                    "Vendor Name",
                    "Mushroom Bulk Rate (Rs)",
                    "Mushroom Pannet Rate (Rs)",
                    "Mushroom B Grade Rate (Rs)",
                    "Baby Corn Rate (Rs)",
                    "Lahsun Rate (Rs)",
                    "Remarks",
                ],
                ["01/12/2025", "Profone", "152.00", "157.00", "75.00", "", "", ""],
            ],
            SHEET_TAB_CUSTOMER_RATES: [
                [
                    "Effective From Date",
                    "Customer Name",
                    "Mushroom Bulk Rate (Rs)",
                    "Mushroom Pannet Rate (Rs)",
                    "Mushroom B Grade Rate (Rs)",
                    "Baby Corn Rate (Rs)",
                    "Lahsun Rate (Rs)",
                    "Remarks",
                ],
                ["01/12/2025", "Dhavade", "170.00", "180.00", "", "", "", ""],
            ],
        }
    )


def test_run_ingestion_loads_raw_tables(settings, sheets_client) -> None:
    summary = run_ingestion(
        settings=settings,
        sheets_client=sheets_client,
        load_id="load-test-001",
    )

    assert summary.status == "success"
    assert len(summary.tables) == 3
    assert summary.total_duration_ms >= 0

    conn = duckdb.connect(str(settings.duckdb_path))
    try:
        txn_count = conn.execute("SELECT COUNT(*) FROM raw.transactions").fetchone()[0]
        vendor_count = conn.execute("SELECT COUNT(*) FROM raw.vendor_rates").fetchone()[0]
        customer_count = conn.execute("SELECT COUNT(*) FROM raw.customer_rates").fetchone()[0]
        snapshot_count = conn.execute(f"SELECT COUNT(*) FROM {SNAPSHOT_TABLE}").fetchone()[0]
    finally:
        conn.close()

    assert txn_count == 1
    assert vendor_count == 1
    assert customer_count == 1
    assert snapshot_count == 3

    table_by_name = {table.table_name: table for table in summary.tables}
    assert table_by_name[RAW_TABLE_TRANSACTIONS].rows_extracted == 1
    assert table_by_name[RAW_TABLE_VENDOR_RATES].rows_extracted == 1
    assert table_by_name[RAW_TABLE_CUSTOMER_RATES].rows_extracted == 1


def test_run_ingestion_is_idempotent_for_transactions(settings, sheets_client) -> None:
    run_ingestion(settings=settings, sheets_client=sheets_client, load_id="load-a")
    run_ingestion(settings=settings, sheets_client=sheets_client, load_id="load-b")

    conn = duckdb.connect(str(settings.duckdb_path))
    try:
        txn_count = conn.execute("SELECT COUNT(*) FROM raw.transactions").fetchone()[0]
        source_row_ids = conn.execute(
            "SELECT source_row_id FROM raw.transactions ORDER BY source_row_number"
        ).fetchall()
    finally:
        conn.close()

    assert txn_count == 1
    assert len(source_row_ids) == 1


def test_run_ingestion_records_deleted_source_rows_on_second_load(settings, sheets_client) -> None:
    run_ingestion(settings=settings, sheets_client=sheets_client, load_id="load-001")

    tabs = dict(sheets_client._tabs)
    tabs[SHEET_TAB_TRANSACTION_LOG] = tabs[SHEET_TAB_TRANSACTION_LOG][:1]
    reduced_client = InMemorySheetsClient(tabs)

    summary = run_ingestion(
        settings=settings,
        sheets_client=reduced_client,
        load_id="load-002",
    )

    txn_summary = next(
        table for table in summary.tables if table.table_name == RAW_TABLE_TRANSACTIONS
    )
    assert txn_summary.rows_extracted == 0
    assert len(txn_summary.newly_deleted_ids) == 1

    conn = duckdb.connect(str(settings.duckdb_path))
    try:
        previous_snapshot = conn.execute(
            f"""
            SELECT is_present
            FROM {SNAPSHOT_TABLE}
            WHERE load_id = 'load-001'
              AND sheet_tab = ?
            """,
            [SHEET_TAB_TRANSACTION_LOG],
        ).fetchone()
    finally:
        conn.close()

    assert previous_snapshot == (True,)
