"""Unit tests for Google Sheets extractors."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from pipelines.config import Settings
from pipelines.constants import (
    SHEET_TAB_CUSTOMER_RATES,
    SHEET_TAB_TRANSACTION_LOG,
    SHEET_TAB_VENDOR_RATES,
)
from pipelines.extractors import (
    IngestionSchemaError,
    extract_customer_rates,
    extract_transactions,
    extract_vendor_rates,
)
from pipelines.sheets import InMemorySheetsClient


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


def test_extract_transactions_maps_and_types_rows(settings, sheets_client) -> None:
    rows = list(extract_transactions(settings=settings, sheets_client=sheets_client))

    assert len(rows) == 1
    row = rows[0]
    assert row["timestamp"] == datetime(2026, 6, 20, 6, 54, 8, tzinfo=UTC)
    assert row["transaction_date_raw"] == date(2026, 6, 18)
    assert row["transaction_type"] == "Purchase (Vendor)"
    assert row["vendor_name"] == "Mane Transport"
    assert row["payment_rs"] == Decimal("1000.00")
    assert row["mushroom_bulk_qty_kg"] == Decimal("2.00")
    assert row["source_row_number"] == 2
    assert row["source_row_id"].startswith("test-sheet-id:Transaction Log:")


def test_extract_vendor_rates(settings, sheets_client) -> None:
    rows = list(extract_vendor_rates(settings=settings, sheets_client=sheets_client))

    assert len(rows) == 1
    assert rows[0]["vendor_name"] == "Profone"
    assert rows[0]["effective_from"] == date(2025, 12, 1)
    assert rows[0]["mushroom_bulk_rate_rs"] == Decimal("152.00")


def test_extract_customer_rates(settings, sheets_client) -> None:
    rows = list(extract_customer_rates(settings=settings, sheets_client=sheets_client))

    assert len(rows) == 1
    assert rows[0]["customer_name"] == "Dhavade"
    assert rows[0]["mushroom_bulk_rate_rs"] == Decimal("170.00")


def test_extract_transactions_skips_blank_rows(settings, sheets_client) -> None:
    tabs = dict(sheets_client._tabs)
    tabs[SHEET_TAB_TRANSACTION_LOG].append(["", "", "", "", "", "", "", "", "", "", "", "", ""])
    client = InMemorySheetsClient(tabs)

    rows = list(extract_transactions(settings=settings, sheets_client=client))

    assert len(rows) == 1


def test_extract_transactions_raises_on_missing_columns(settings, sheets_client) -> None:
    tabs = dict(sheets_client._tabs)
    tabs[SHEET_TAB_TRANSACTION_LOG][0] = tabs[SHEET_TAB_TRANSACTION_LOG][0][:-1]
    client = InMemorySheetsClient(tabs)

    with pytest.raises(IngestionSchemaError, match="missing required columns"):
        list(extract_transactions(settings=settings, sheets_client=client))


def test_identical_transactions_are_disambiguated(settings, sheets_client) -> None:
    tabs = dict(sheets_client._tabs)
    duplicate = tabs[SHEET_TAB_TRANSACTION_LOG][1]
    tabs[SHEET_TAB_TRANSACTION_LOG].append(duplicate)
    client = InMemorySheetsClient(tabs)

    rows = list(extract_transactions(settings=settings, sheets_client=client))

    assert len(rows) == 2
    assert rows[0]["source_row_id"] != rows[1]["source_row_id"]
    assert rows[1]["source_row_id"].endswith(":row3")
