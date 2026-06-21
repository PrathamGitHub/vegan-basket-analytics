"""Source snapshot diffing and soft-delete handling.

Each pipeline run performs a full sheet read, compares the current set of
``source_row_id`` values with the previously active set, and marks missing rows
as soft-deleted at source.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

import duckdb

from pipelines.constants import DELETION_REASON_SOURCE_REMOVED

SNAPSHOT_TABLE = "etl_source_snapshot"


@dataclass(frozen=True, slots=True)
class SnapshotRow:
    """One row observed in the current source extract."""

    source_row_id: str
    source_row_number: int
    sheet_tab: str


@dataclass(frozen=True, slots=True)
class DeletionDiff:
    """Rows that disappeared from the latest source snapshot."""

    newly_deleted_ids: tuple[str, ...]
    reactivated_ids: tuple[str, ...]


def ensure_snapshot_table(conn: duckdb.DuckDBPyConnection) -> None:
    """Create the snapshot audit table if it does not exist."""
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {SNAPSHOT_TABLE} (
            load_id VARCHAR NOT NULL,
            sheet_tab VARCHAR NOT NULL,
            source_row_id VARCHAR NOT NULL,
            source_row_number INTEGER NOT NULL,
            first_seen_at TIMESTAMP NOT NULL,
            last_seen_at TIMESTAMP NOT NULL,
            is_present BOOLEAN NOT NULL,
            PRIMARY KEY (load_id, sheet_tab, source_row_id)
        )
        """
    )


def diff_against_previous(
    conn: duckdb.DuckDBPyConnection,
    *,
    sheet_tab: str,
    current_ids: Iterable[str],
    load_id: str,
) -> DeletionDiff:
    """Compare current source IDs with the last load that marked rows present."""
    ensure_snapshot_table(conn)
    current_set = set(current_ids)
    previous_rows = conn.execute(
        f"""
        SELECT source_row_id
        FROM {SNAPSHOT_TABLE}
        WHERE sheet_tab = ?
          AND is_present = TRUE
          AND load_id = (
              SELECT MAX(load_id)
              FROM {SNAPSHOT_TABLE}
              WHERE sheet_tab = ?
                AND is_present = TRUE
                AND load_id <> ?
          )
        """,
        [sheet_tab, sheet_tab, load_id],
    ).fetchall()
    previous_active = {row[0] for row in previous_rows}
    newly_deleted = tuple(sorted(previous_active - current_set))
    reactivated = tuple(sorted(current_set & previous_active))
    return DeletionDiff(newly_deleted_ids=newly_deleted, reactivated_ids=reactivated)


def record_snapshot(
    conn: duckdb.DuckDBPyConnection,
    *,
    load_id: str,
    rows: Sequence[SnapshotRow],
    observed_at: datetime | None = None,
    sheet_tab: str | None = None,
) -> None:
    """Persist the current source snapshot for a load."""
    ensure_snapshot_table(conn)
    seen_at = observed_at or datetime.now(tz=UTC)
    resolved_tab = rows[0].sheet_tab if rows else sheet_tab
    if resolved_tab is None:
        return

    if rows:
        conn.executemany(
            f"""
            INSERT INTO {SNAPSHOT_TABLE} AS target (
                load_id,
                sheet_tab,
                source_row_id,
                source_row_number,
                first_seen_at,
                last_seen_at,
                is_present
            )
            VALUES (?, ?, ?, ?, ?, ?, TRUE)
            ON CONFLICT (load_id, sheet_tab, source_row_id) DO UPDATE SET
                source_row_number = excluded.source_row_number,
                last_seen_at = excluded.last_seen_at,
                is_present = TRUE
            """,
            [
                [
                    load_id,
                    row.sheet_tab,
                    row.source_row_id,
                    row.source_row_number,
                    seen_at,
                    seen_at,
                ]
                for row in rows
            ],
        )

    current_ids = [row.source_row_id for row in rows]
    conn.execute(
        f"""
        UPDATE {SNAPSHOT_TABLE}
        SET is_present = FALSE,
            last_seen_at = ?
        WHERE load_id = ?
          AND sheet_tab = ?
          AND source_row_id NOT IN (SELECT UNNEST(?))
        """,
        [seen_at, load_id, resolved_tab, current_ids],
    )


def apply_staging_soft_deletes(
    conn: duckdb.DuckDBPyConnection,
    *,
    staging_table: str,
    deleted_source_row_ids: Sequence[str],
    load_id: str,
    deleted_at: datetime | None = None,
) -> int:
    """Mark staging rows removed from Google Sheets as soft-deleted."""
    if not deleted_source_row_ids:
        return 0

    deleted_ts = deleted_at or datetime.now(tz=UTC)
    conn.execute(
        f"""
        UPDATE {staging_table}
        SET is_deleted = TRUE,
            deleted_at = ?,
            deletion_reason = ?,
            deleted_by_load_id = ?
        WHERE source_row_id IN (SELECT UNNEST(?))
          AND COALESCE(is_deleted, FALSE) = FALSE
        """,
        [deleted_ts, DELETION_REASON_SOURCE_REMOVED, load_id, list(deleted_source_row_ids)],
    )
    result = conn.execute(
        f"""
        SELECT COUNT(*)
        FROM {staging_table}
        WHERE source_row_id IN (SELECT UNNEST(?))
          AND is_deleted = TRUE
          AND deleted_by_load_id = ?
        """,
        [list(deleted_source_row_ids), load_id],
    ).fetchone()
    return int(result[0]) if result else 0


def reactivate_staging_rows(
    conn: duckdb.DuckDBPyConnection,
    *,
    staging_table: str,
    present_source_row_ids: Sequence[str],
    load_id: str,
    observed_at: datetime | None = None,
) -> int:
    """Clear soft-delete flags when a previously removed row reappears in source."""
    if not present_source_row_ids:
        return 0

    seen_at = observed_at or datetime.now(tz=UTC)
    conn.execute(
        f"""
        UPDATE {staging_table}
        SET is_deleted = FALSE,
            deleted_at = NULL,
            deletion_reason = NULL,
            deleted_by_load_id = NULL,
            last_seen_load_id = ?,
            last_seen_at = ?
        WHERE source_row_id IN (SELECT UNNEST(?))
          AND COALESCE(is_deleted, FALSE) = TRUE
        """,
        [load_id, seen_at, list(present_source_row_ids)],
    )
    result = conn.execute(
        f"""
        SELECT COUNT(*)
        FROM {staging_table}
        WHERE source_row_id IN (SELECT UNNEST(?))
          AND COALESCE(is_deleted, FALSE) = FALSE
          AND last_seen_load_id = ?
        """,
        [list(present_source_row_ids), load_id],
    ).fetchone()
    return int(result[0]) if result else 0


def ensure_staging_lifecycle_columns(conn: duckdb.DuckDBPyConnection, staging_table: str) -> None:
    """Add soft-delete lifecycle columns to a staging table when missing."""
    existing = {row[1] for row in conn.execute(f"PRAGMA table_info('{staging_table}')").fetchall()}
    columns = {
        "source_row_number": "INTEGER",
        "is_deleted": "BOOLEAN DEFAULT FALSE",
        "deleted_at": "TIMESTAMP",
        "deletion_reason": "VARCHAR",
        "deleted_by_load_id": "VARCHAR",
        "last_seen_load_id": "VARCHAR",
        "last_seen_at": "TIMESTAMP",
    }
    for name, ddl in columns.items():
        if name not in existing:
            conn.execute(f"ALTER TABLE {staging_table} ADD COLUMN {name} {ddl}")
