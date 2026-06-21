"""dbt model tests — ingest fixture data then run transformations."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest

from pipelines.config import Settings
from pipelines.constants import (
    SHEET_TAB_CUSTOMER_RATES,
    SHEET_TAB_TRANSACTION_LOG,
    SHEET_TAB_VENDOR_RATES,
)
from pipelines.ingest import run_ingestion
from pipelines.sheets import InMemorySheetsClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DBT_DIR = PROJECT_ROOT / "dbt"
PYTHON = sys.executable


@pytest.fixture
def warehouse_settings(tmp_path) -> Settings:
    data_dir = tmp_path / "data"
    duckdb_path = data_dir / "warehouse.duckdb"
    profiles_dir = tmp_path / "dbt_profiles"
    profiles_dir.mkdir()
    profiles_dir.joinpath("profiles.yml").write_text(
        f"""
vegan_basket:
  target: dev
  outputs:
    dev:
      type: duckdb
      path: '{duckdb_path}'
      schema: analytics
      threads: 2
"""
    )
    return Settings(
        app_env="test",
        log_level="INFO",
        log_format="console",
        timezone="Asia/Kolkata",
        data_dir=data_dir,
        duckdb_path=duckdb_path,
        dbt_project_dir=DBT_DIR,
        dbt_profiles_dir=profiles_dir,
        rill_project_dir=tmp_path / "rill",
        google_sheet_id="test-sheet-id",
        google_service_account_file=tmp_path / "credentials.json",
        dlt_pipeline_name="vegan_basket_dbt_test",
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
                ["01/12/2025", "Mane Transport", "152.00", "157.00", "75.00", "", "", ""],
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


def _run_dbt(settings: Settings, *args: str) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "DUCKDB_PATH": str(settings.duckdb_path)}
    cmd = [
        PYTHON,
        "-m",
        "dbt.cli.main",
        *args,
        "--no-partial-parse",
        "--project-dir",
        str(settings.dbt_project_dir),
        "--profiles-dir",
        str(settings.dbt_profiles_dir),
    ]
    return subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        env=env,
        cwd=PROJECT_ROOT,
    )


def test_dbt_run_and_business_events(warehouse_settings, sheets_client) -> None:
    run_ingestion(
        settings=warehouse_settings,
        sheets_client=sheets_client,
        load_id="dbt-test-load",
    )

    for dbt_command in (("seed",), ("run",), ("test",), ("docs", "generate")):
        result = _run_dbt(warehouse_settings, *dbt_command)
        assert result.returncode == 0, result.stdout + result.stderr

    conn = duckdb.connect(str(warehouse_settings.duckdb_path))
    try:
        txn_type = conn.execute(
            "SELECT transaction_type FROM analytics_staging.stg_transaction_log"
        ).fetchone()
        assert txn_type == ("Purchase",)

        items = conn.execute(
            """
            SELECT business_event_type, product_code, rate_rs, rate_lookup_status
            FROM analytics_intermediate.int_transaction_items
            ORDER BY product_code
            """
        ).fetchall()
        assert len(items) == 2
        assert all(row[0] == "inventory_purchase" for row in items)
        assert all(row[3] == "matched" for row in items)
        rates_by_product = {row[1]: row[2] for row in items}
        assert rates_by_product["mushroom_bulk"] == 152.00
        assert rates_by_product["mushroom_b_grade"] == 75.00

        events = conn.execute(
            """
            SELECT business_event_type, amount_rs
            FROM analytics_intermediate.int_business_events
            """
        ).fetchall()
        assert events == [("vendor_payment", 1000.00)]

        summary = conn.execute(
            """
            SELECT check_id, check_score, quality_score, warning_rate_pct
            FROM analytics_quality.validation_summary
            ORDER BY check_id
            """
        ).fetchall()
        assert len(summary) == 10
        overall = next(row for row in summary if row[0] == "overall")
        assert overall[1] is not None
        assert overall[2] == 100.0
        assert overall[3] == 0.0

        details = conn.execute(
            "SELECT COUNT(*) FROM analytics_quality.validation_details"
        ).fetchone()
        assert details == (0,)
    finally:
        conn.close()


def test_validation_details_flags_violations(warehouse_settings) -> None:
    """Quality checks surface warnings without blocking the pipeline."""
    client = InMemorySheetsClient(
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
                    "",
                    "Sale (Customer)",
                    "Mane Transport",
                    "Unknown Customer",
                    "-500.00",
                    "Cash",
                    "",
                    "",
                    "",
                    "",
                    "",
                    "refund",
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
                ["01/12/2025", "Mane Transport", "152.00", "157.00", "75.00", "", "", ""],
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
    run_ingestion(
        settings=warehouse_settings,
        sheets_client=client,
        load_id="dq-violation-load",
    )

    for dbt_command in (("seed",), ("run",), ("test",)):
        result = _run_dbt(warehouse_settings, *dbt_command)
        assert result.returncode == 0, result.stdout + result.stderr

    conn = duckdb.connect(str(warehouse_settings.duckdb_path))
    try:
        checks = conn.execute(
            """
            SELECT check_id
            FROM analytics_quality.validation_details
            ORDER BY check_id
            """
        ).fetchall()
        check_ids = {row[0] for row in checks}
        assert "quality_unknown_customer" in check_ids
        assert "quality_negative_payment" in check_ids
        assert "quality_suspicious_business_event" in check_ids

        overall = conn.execute(
            """
            SELECT quality_score, warning_rate_pct
            FROM analytics_quality.validation_summary
            WHERE check_id = 'overall'
            """
        ).fetchone()
        assert overall is not None
        assert overall[0] < 100.0
        assert overall[1] > 0.0
    finally:
        conn.close()
