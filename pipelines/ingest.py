"""Orchestrate dlt ingestion into DuckDB and record source snapshots."""

from __future__ import annotations

import os
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import dlt
import duckdb

from pipelines.columns import RAW_TABLE_DDL
from pipelines.config import Settings, get_settings
from pipelines.constants import (
    RAW_TABLE_CUSTOMER_RATES,
    RAW_TABLE_TRANSACTIONS,
    RAW_TABLE_VENDOR_RATES,
    SHEET_TAB_CUSTOMER_RATES,
    SHEET_TAB_TRANSACTION_LOG,
    SHEET_TAB_VENDOR_RATES,
)
from pipelines.extractors import (
    customer_rates_dlt_resource,
    extract_customer_rates,
    extract_transactions,
    extract_vendor_rates,
    transactions_dlt_resource,
    vendor_rates_dlt_resource,
)
from pipelines.logging_config import get_logger
from pipelines.sheets import GoogleSheetsClient, SheetsClient
from pipelines.snapshot import SnapshotRow, diff_against_previous, record_snapshot

logger = get_logger("pipelines.ingest")


@dataclass(frozen=True, slots=True)
class TableIngestionSummary:
    """Per-table ingestion metrics."""

    table_name: str
    sheet_tab: str
    rows_extracted: int
    rows_loaded: int
    duration_ms: int
    newly_deleted_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class IngestionSummary:
    """Full pipeline run summary."""

    load_id: str
    status: str
    tables: tuple[TableIngestionSummary, ...]
    total_duration_ms: int
    dlt_load_ids: tuple[str, ...]


def configure_dlt_runtime(settings: Settings) -> None:
    """Point dlt state to the project data directory and disable telemetry."""
    dlt_dir = settings.data_dir / "dlt"
    dlt_dir.mkdir(parents=True, exist_ok=True)
    os.environ["DLT_HOME"] = str(dlt_dir)
    os.environ["RUNTIME__DLTHUB_TELEMETRY"] = "false"


def create_dlt_pipeline(settings: Settings) -> dlt.Pipeline:
    """Build a dlt pipeline targeting the configured DuckDB warehouse."""
    configure_dlt_runtime(settings)
    pipelines_dir = settings.data_dir / "dlt" / "pipelines"
    pipelines_dir.mkdir(parents=True, exist_ok=True)
    return dlt.pipeline(
        pipeline_name=settings.dlt_pipeline_name,
        destination=dlt.destinations.duckdb(credentials={"database": str(settings.duckdb_path)}),
        dataset_name=settings.dlt_dataset_name,
        pipelines_dir=str(pipelines_dir),
    )


def _count_extracted_rows(extractor, **kwargs: Any) -> tuple[list[dict[str, Any]], int]:
    rows = list(extractor(**kwargs))
    return rows, len(rows)


def _table_row_count(conn: duckdb.DuckDBPyConnection, *, schema: str, table: str) -> int:
    result = conn.execute(f"SELECT COUNT(*) FROM {schema}.{table}").fetchone()
    return int(result[0]) if result else 0


def _ensure_raw_table_schema(
    conn: duckdb.DuckDBPyConnection,
    *,
    schema: str,
    table: str,
) -> None:
    """Ensure dlt-created raw tables expose the full documented column set."""
    columns = RAW_TABLE_DDL.get(table)
    if columns is None:
        return
    conn.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    existing = {
        row[0]
        for row in conn.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = ?
              AND table_name = ?
            """,
            [schema, table],
        ).fetchall()
    }
    if not existing:
        return
    for column_name, column_type in columns.items():
        if column_name not in existing:
            conn.execute(
                f"ALTER TABLE {schema}.{table} "
                f"ADD COLUMN IF NOT EXISTS {column_name} {column_type}"
            )


def _record_tab_snapshot(
    conn: duckdb.DuckDBPyConnection,
    *,
    load_id: str,
    sheet_tab: str,
    rows: list[dict[str, Any]],
    observed_at: datetime,
) -> tuple[str, ...]:
    snapshot_rows = [
        SnapshotRow(
            source_row_id=row["source_row_id"],
            source_row_number=row["source_row_number"],
            sheet_tab=sheet_tab,
        )
        for row in rows
    ]
    diff = diff_against_previous(
        conn,
        sheet_tab=sheet_tab,
        current_ids=[row.source_row_id for row in snapshot_rows],
        load_id=load_id,
    )
    record_snapshot(
        conn, load_id=load_id, rows=snapshot_rows, observed_at=observed_at, sheet_tab=sheet_tab
    )
    return diff.newly_deleted_ids


def run_ingestion(
    *,
    settings: Settings | None = None,
    sheets_client: SheetsClient | None = None,
    load_id: str | None = None,
) -> IngestionSummary:
    """Extract all worksheets and load them into the raw DuckDB schema."""
    resolved_settings = settings or get_settings()
    resolved_settings.ensure_directories()
    client = sheets_client or GoogleSheetsClient(settings=resolved_settings)
    run_load_id = load_id or str(uuid.uuid4())
    observed_at = datetime.now(tz=UTC)
    pipeline = create_dlt_pipeline(resolved_settings)

    extract_specs = (
        (RAW_TABLE_TRANSACTIONS, SHEET_TAB_TRANSACTION_LOG, extract_transactions),
        (RAW_TABLE_VENDOR_RATES, SHEET_TAB_VENDOR_RATES, extract_vendor_rates),
        (RAW_TABLE_CUSTOMER_RATES, SHEET_TAB_CUSTOMER_RATES, extract_customer_rates),
    )

    extracted: dict[str, list[dict[str, Any]]] = {}
    table_summaries: list[TableIngestionSummary] = []
    total_started = time.perf_counter()

    extract_kwargs = {"settings": resolved_settings, "sheets_client": client}
    for table_name, _sheet_tab, extractor in extract_specs:
        started = time.perf_counter()
        rows, count = _count_extracted_rows(extractor, **extract_kwargs)
        extracted[table_name] = rows
        duration_ms = int((time.perf_counter() - started) * 1000)
        logger.info(
            "extract_complete",
            load_id=run_load_id,
            table=table_name,
            rows_extracted=count,
            duration_ms=duration_ms,
        )

    load_started = time.perf_counter()
    load_info = pipeline.run(
        [
            transactions_dlt_resource(
                settings=resolved_settings,
                rows=extracted[RAW_TABLE_TRANSACTIONS],
            ),
            vendor_rates_dlt_resource(
                settings=resolved_settings,
                rows=extracted[RAW_TABLE_VENDOR_RATES],
            ),
            customer_rates_dlt_resource(
                settings=resolved_settings,
                rows=extracted[RAW_TABLE_CUSTOMER_RATES],
            ),
        ]
    )
    load_duration_ms = int((time.perf_counter() - load_started) * 1000)
    logger.info(
        "dlt_load_complete",
        load_id=run_load_id,
        duration_ms=load_duration_ms,
        dlt_load_ids=list(load_info.loads_ids),
    )

    conn = duckdb.connect(str(resolved_settings.duckdb_path))
    try:
        schema = resolved_settings.dlt_dataset_name
        for table_name, _sheet_tab, _extractor in extract_specs:
            _ensure_raw_table_schema(conn, schema=schema, table=table_name)
        for table_name, sheet_tab, _extractor in extract_specs:
            rows = extracted[table_name]
            per_table_started = time.perf_counter()
            newly_deleted = _record_tab_snapshot(
                conn,
                load_id=run_load_id,
                sheet_tab=sheet_tab,
                rows=rows,
                observed_at=observed_at,
            )
            rows_loaded = _table_row_count(conn, schema=schema, table=table_name)
            duration_ms = int((time.perf_counter() - per_table_started) * 1000)
            table_summaries.append(
                TableIngestionSummary(
                    table_name=table_name,
                    sheet_tab=sheet_tab,
                    rows_extracted=len(rows),
                    rows_loaded=rows_loaded,
                    duration_ms=duration_ms,
                    newly_deleted_ids=newly_deleted,
                )
            )
    finally:
        conn.close()

    total_duration_ms = int((time.perf_counter() - total_started) * 1000)
    summary = IngestionSummary(
        load_id=run_load_id,
        status="success",
        tables=tuple(table_summaries),
        total_duration_ms=total_duration_ms,
        dlt_load_ids=tuple(load_info.loads_ids),
    )
    logger.info(
        "ingestion_summary",
        load_id=summary.load_id,
        status=summary.status,
        total_duration_ms=summary.total_duration_ms,
        dlt_load_ids=list(summary.dlt_load_ids),
        tables={
            table.table_name: {
                "sheet_tab": table.sheet_tab,
                "rows_extracted": table.rows_extracted,
                "rows_loaded": table.rows_loaded,
                "duration_ms": table.duration_ms,
                "newly_deleted_source_rows": len(table.newly_deleted_ids),
            }
            for table in summary.tables
        },
    )
    return summary
