"""Reusable Google Sheets extractors for the raw DuckDB layer."""

from __future__ import annotations

from collections.abc import Iterator
from decimal import Decimal
from typing import Any

import dlt

from pipelines.columns import (
    CUSTOMER_RATES_COLUMNS,
    CUSTOMER_RATES_DLT_COLUMNS,
    TRANSACTION_LOG_COLUMNS,
    TRANSACTIONS_DLT_COLUMNS,
    VENDOR_RATES_COLUMNS,
    VENDOR_RATES_DLT_COLUMNS,
)
from pipelines.config import Settings, get_settings
from pipelines.constants import (
    RAW_TABLE_CUSTOMER_RATES,
    RAW_TABLE_TRANSACTIONS,
    RAW_TABLE_VENDOR_RATES,
    SHEET_TAB_CUSTOMER_RATES,
    SHEET_TAB_TRANSACTION_LOG,
    SHEET_TAB_VENDOR_RATES,
)
from pipelines.identity import (
    RateSheetIdentity,
    TransactionLogIdentity,
    disambiguate_source_row_id,
)
from pipelines.parsing import (
    is_blank_row,
    normalize_string,
    parse_date,
    parse_decimal,
    parse_timestamp,
)
from pipelines.sheets import GoogleSheetsClient, SheetsClient


class IngestionSchemaError(Exception):
    """Raised when a worksheet is missing required column headers."""


def _validate_headers(*, actual: list[str], expected: dict[str, str], sheet_tab: str) -> None:
    missing = [header for header in expected if header not in actual]
    if missing:
        msg = f"Worksheet {sheet_tab!r} is missing required columns: {missing}"
        raise IngestionSchemaError(msg)


def _row_dict(
    *, headers: list[str], values: list[str], column_map: dict[str, str]
) -> dict[str, str]:
    padded = values + [""] * max(0, len(headers) - len(values))
    raw_by_header = dict(zip(headers, padded, strict=False))
    return {target: raw_by_header.get(source, "") for source, target in column_map.items()}


def _assign_source_row_ids(
    rows: list[dict[str, Any]],
    *,
    sheet_id: str,
    sheet_tab: str,
    id_builder,
) -> None:
    seen: dict[str, int] = {}
    for row in rows:
        base_id = id_builder(row)
        if base_id in seen:
            row["source_row_id"] = disambiguate_source_row_id(
                base_id,
                source_row_number=row["source_row_number"],
            )
        else:
            row["source_row_id"] = base_id
            seen[base_id] = row["source_row_number"]


def _extract_tab_rows(
    *,
    client: SheetsClient,
    settings: Settings,
    sheet_tab: str,
    column_map: dict[str, str],
    row_parser,
    id_builder,
) -> list[dict[str, Any]]:
    sheet_rows = client.read_tab(sheet_tab=sheet_tab)
    if not sheet_rows:
        msg = f"Worksheet {sheet_tab!r} is empty"
        raise IngestionSchemaError(msg)

    headers = sheet_rows[0]
    _validate_headers(actual=headers, expected=column_map, sheet_tab=sheet_tab)

    parsed_rows: list[dict[str, Any]] = []
    for row_index, raw_values in enumerate(sheet_rows[1:], start=2):
        if is_blank_row(raw_values):
            continue
        raw = _row_dict(headers=headers, values=raw_values, column_map=column_map)
        parsed = row_parser(raw)
        parsed["source_row_number"] = row_index
        parsed_rows.append(parsed)

    _assign_source_row_ids(
        parsed_rows,
        sheet_id=settings.google_sheet_id,
        sheet_tab=sheet_tab,
        id_builder=id_builder,
    )
    return parsed_rows


def _parse_transaction_row(raw: dict[str, str], *, timezone: str) -> dict[str, Any]:
    return {
        "timestamp": parse_timestamp(raw["timestamp"], timezone=timezone),
        "transaction_date_raw": parse_date(raw["transaction_date_raw"]),
        "transaction_type": normalize_string(raw["transaction_type"]),
        "vendor_name": normalize_string(raw["vendor_name"]),
        "customer_name": normalize_string(raw["customer_name"]) or "",
        "payment_rs": parse_decimal(raw["payment_rs"]) or Decimal("0"),
        "payment_mode": normalize_string(raw["payment_mode"]),
        "mushroom_bulk_qty_kg": parse_decimal(raw["mushroom_bulk_qty_kg"]) or Decimal("0"),
        "mushroom_pannet_qty_kg": parse_decimal(raw["mushroom_pannet_qty_kg"]) or Decimal("0"),
        "mushroom_b_grade_qty_kg": parse_decimal(raw["mushroom_b_grade_qty_kg"]) or Decimal("0"),
        "baby_corn_qty_kg": parse_decimal(raw["baby_corn_qty_kg"]) or Decimal("0"),
        "lahsun_qty_kg": parse_decimal(raw["lahsun_qty_kg"]) or Decimal("0"),
        "remarks": normalize_string(raw["remarks"]),
    }


def _transaction_id(row: dict[str, Any], *, settings: Settings) -> str:
    identity = TransactionLogIdentity(
        timestamp=row["timestamp"],
        transaction_date_raw=row["transaction_date_raw"],
        transaction_type=row["transaction_type"],
        vendor_name=row["vendor_name"],
        customer_name=row["customer_name"],
        payment_rs=row["payment_rs"],
        payment_mode=row["payment_mode"],
        mushroom_bulk_qty_kg=row["mushroom_bulk_qty_kg"],
        mushroom_pannet_qty_kg=row["mushroom_pannet_qty_kg"],
        mushroom_b_grade_qty_kg=row["mushroom_b_grade_qty_kg"],
        baby_corn_qty_kg=row["baby_corn_qty_kg"],
        lahsun_qty_kg=row["lahsun_qty_kg"],
        remarks=row["remarks"],
    )
    return identity.source_row_id(
        sheet_id=settings.google_sheet_id,
        sheet_tab=SHEET_TAB_TRANSACTION_LOG,
    )


def _parse_rate_row(raw: dict[str, str], *, counterparty_field: str) -> dict[str, Any]:
    return {
        "effective_from": parse_date(raw["effective_from"]),
        counterparty_field: normalize_string(raw[counterparty_field]),
        "mushroom_bulk_rate_rs": parse_decimal(raw["mushroom_bulk_rate_rs"]),
        "mushroom_pannet_rate_rs": parse_decimal(raw["mushroom_pannet_rate_rs"]),
        "mushroom_b_grade_rate_rs": parse_decimal(raw["mushroom_b_grade_rate_rs"]),
        "baby_corn_rate_rs": parse_decimal(raw["baby_corn_rate_rs"]),
        "lahsun_rate_rs": parse_decimal(raw["lahsun_rate_rs"]),
        "remarks": normalize_string(raw["remarks"]) or "",
    }


def _rate_id(
    row: dict[str, Any],
    *,
    settings: Settings,
    sheet_tab: str,
    counterparty_field: str,
) -> str:
    identity = RateSheetIdentity(
        effective_from=row["effective_from"],
        counterparty_name=row[counterparty_field],
        mushroom_bulk_rate_rs=row["mushroom_bulk_rate_rs"],
        mushroom_pannet_rate_rs=row["mushroom_pannet_rate_rs"],
        mushroom_b_grade_rate_rs=row["mushroom_b_grade_rate_rs"],
        baby_corn_rate_rs=row["baby_corn_rate_rs"],
        lahsun_rate_rs=row["lahsun_rate_rs"],
        remarks=row["remarks"],
    )
    return identity.source_row_id(
        sheet_id=settings.google_sheet_id,
        sheet_tab=sheet_tab,
        counterparty_field=counterparty_field,
    )


def extract_transactions(
    *,
    settings: Settings | None = None,
    sheets_client: SheetsClient | None = None,
) -> Iterator[dict[str, Any]]:
    """Extract Transaction Log rows for the raw layer."""
    resolved_settings = settings or get_settings()
    client = sheets_client or GoogleSheetsClient(settings=resolved_settings)
    rows = _extract_tab_rows(
        client=client,
        settings=resolved_settings,
        sheet_tab=SHEET_TAB_TRANSACTION_LOG,
        column_map=TRANSACTION_LOG_COLUMNS,
        row_parser=lambda raw: _parse_transaction_row(raw, timezone=resolved_settings.timezone),
        id_builder=lambda row: _transaction_id(row, settings=resolved_settings),
    )
    yield from rows


def extract_vendor_rates(
    *,
    settings: Settings | None = None,
    sheets_client: SheetsClient | None = None,
) -> Iterator[dict[str, Any]]:
    """Extract Vendor Rates rows for the raw layer."""
    resolved_settings = settings or get_settings()
    client = sheets_client or GoogleSheetsClient(settings=resolved_settings)
    rows = _extract_tab_rows(
        client=client,
        settings=resolved_settings,
        sheet_tab=SHEET_TAB_VENDOR_RATES,
        column_map=VENDOR_RATES_COLUMNS,
        row_parser=lambda raw: _parse_rate_row(raw, counterparty_field="vendor_name"),
        id_builder=lambda row: _rate_id(
            row,
            settings=resolved_settings,
            sheet_tab=SHEET_TAB_VENDOR_RATES,
            counterparty_field="vendor_name",
        ),
    )
    yield from rows


def extract_customer_rates(
    *,
    settings: Settings | None = None,
    sheets_client: SheetsClient | None = None,
) -> Iterator[dict[str, Any]]:
    """Extract Customer Rates rows for the raw layer."""
    resolved_settings = settings or get_settings()
    client = sheets_client or GoogleSheetsClient(settings=resolved_settings)
    rows = _extract_tab_rows(
        client=client,
        settings=resolved_settings,
        sheet_tab=SHEET_TAB_CUSTOMER_RATES,
        column_map=CUSTOMER_RATES_COLUMNS,
        row_parser=lambda raw: _parse_rate_row(raw, counterparty_field="customer_name"),
        id_builder=lambda row: _rate_id(
            row,
            settings=resolved_settings,
            sheet_tab=SHEET_TAB_CUSTOMER_RATES,
            counterparty_field="customer_name",
        ),
    )
    yield from rows


def transactions_dlt_resource(
    *,
    settings: Settings | None = None,
    sheets_client: SheetsClient | None = None,
    rows: list[dict[str, Any]] | None = None,
) -> Any:
    """dlt resource for raw.transactions (merge on source_row_id)."""

    @dlt.resource(
        name=RAW_TABLE_TRANSACTIONS,
        primary_key="source_row_id",
        write_disposition="merge",
        columns=TRANSACTIONS_DLT_COLUMNS,
        schema_contract={"columns": "freeze"},
    )
    def _resource() -> Iterator[dict[str, Any]]:
        if rows is not None:
            yield from rows
        else:
            yield from extract_transactions(settings=settings, sheets_client=sheets_client)

    return _resource()


def vendor_rates_dlt_resource(
    *,
    settings: Settings | None = None,
    sheets_client: SheetsClient | None = None,
    rows: list[dict[str, Any]] | None = None,
) -> Any:
    """dlt resource for raw.vendor_rates (full replace each run)."""

    @dlt.resource(
        name=RAW_TABLE_VENDOR_RATES,
        write_disposition="replace",
        columns=VENDOR_RATES_DLT_COLUMNS,
        schema_contract={"columns": "freeze"},
    )
    def _resource() -> Iterator[dict[str, Any]]:
        if rows is not None:
            yield from rows
        else:
            yield from extract_vendor_rates(settings=settings, sheets_client=sheets_client)

    return _resource()


def customer_rates_dlt_resource(
    *,
    settings: Settings | None = None,
    sheets_client: SheetsClient | None = None,
    rows: list[dict[str, Any]] | None = None,
) -> Any:
    """dlt resource for raw.customer_rates (full replace each run)."""

    @dlt.resource(
        name=RAW_TABLE_CUSTOMER_RATES,
        write_disposition="replace",
        columns=CUSTOMER_RATES_DLT_COLUMNS,
        schema_contract={"columns": "freeze"},
    )
    def _resource() -> Iterator[dict[str, Any]]:
        if rows is not None:
            yield from rows
        else:
            yield from extract_customer_rates(settings=settings, sheets_client=sheets_client)

    return _resource()
