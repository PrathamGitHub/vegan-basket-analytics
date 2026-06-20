"""Orchestrate snapshot diffing and staging soft-delete updates."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import duckdb

from pipelines.snapshot import (
    DeletionDiff,
    SnapshotRow,
    apply_staging_soft_deletes,
    diff_against_previous,
    ensure_staging_lifecycle_columns,
    reactivate_staging_rows,
    record_snapshot,
)


@dataclass(frozen=True, slots=True)
class DeletionProcessingResult:
    diff: DeletionDiff
    soft_deleted_count: int
    reactivated_count: int


def process_source_deletions(
    conn: duckdb.DuckDBPyConnection,
    *,
    sheet_tab: str,
    staging_table: str,
    rows: list[SnapshotRow],
    load_id: str,
    observed_at: datetime | None = None,
) -> DeletionProcessingResult:
    """Detect rows removed from Google Sheets and soft-delete them in staging."""
    ensure_staging_lifecycle_columns(conn, staging_table)
    current_ids = [row.source_row_id for row in rows]
    diff = diff_against_previous(
        conn,
        sheet_tab=sheet_tab,
        current_ids=current_ids,
        load_id=load_id,
    )
    soft_deleted_count = apply_staging_soft_deletes(
        conn,
        staging_table=staging_table,
        deleted_source_row_ids=diff.newly_deleted_ids,
        load_id=load_id,
        deleted_at=observed_at,
    )
    reactivated_count = reactivate_staging_rows(
        conn,
        staging_table=staging_table,
        present_source_row_ids=current_ids,
        load_id=load_id,
        observed_at=observed_at,
    )
    record_snapshot(conn, load_id=load_id, rows=rows, observed_at=observed_at)
    return DeletionProcessingResult(
        diff=diff,
        soft_deleted_count=soft_deleted_count,
        reactivated_count=reactivated_count,
    )
