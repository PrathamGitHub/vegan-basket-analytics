"""Tests for source snapshot diffing and soft-delete handling."""

from __future__ import annotations

import duckdb

from pipelines.deletion import process_source_deletions
from pipelines.snapshot import SnapshotRow


def _create_staging_table(conn: duckdb.DuckDBPyConnection) -> None:
    conn.execute(
        """
        CREATE TABLE stg_transaction_log (
            source_row_id VARCHAR PRIMARY KEY,
            payment_rs DECIMAL(12, 2)
        )
        """
    )
    conn.execute(
        """
        INSERT INTO stg_transaction_log (source_row_id, payment_rs) VALUES
            ('sheet:Transaction Log:aaaaaaaaaaaaaaaa', 100.00),
            ('sheet:Transaction Log:bbbbbbbbbbbbbbbb', 200.00)
        """
    )


def _snapshot_rows(ids: list[str]) -> list[SnapshotRow]:
    return [
        SnapshotRow(
            source_row_id=source_row_id, source_row_number=index + 2, sheet_tab="Transaction Log"
        )
        for index, source_row_id in enumerate(ids)
    ]


def test_first_load_records_snapshot_without_deletions() -> None:
    conn = duckdb.connect(":memory:")
    _create_staging_table(conn)
    ids = ["sheet:Transaction Log:aaaaaaaaaaaaaaaa", "sheet:Transaction Log:bbbbbbbbbbbbbbbb"]

    result = process_source_deletions(
        conn,
        sheet_tab="Transaction Log",
        staging_table="stg_transaction_log",
        rows=_snapshot_rows(ids),
        load_id="load-001",
    )

    assert result.diff.newly_deleted_ids == ()
    assert result.soft_deleted_count == 0


def test_second_load_soft_deletes_missing_source_rows() -> None:
    conn = duckdb.connect(":memory:")
    _create_staging_table(conn)
    all_ids = ["sheet:Transaction Log:aaaaaaaaaaaaaaaa", "sheet:Transaction Log:bbbbbbbbbbbbbbbb"]
    remaining_ids = ["sheet:Transaction Log:aaaaaaaaaaaaaaaa"]

    process_source_deletions(
        conn,
        sheet_tab="Transaction Log",
        staging_table="stg_transaction_log",
        rows=_snapshot_rows(all_ids),
        load_id="load-001",
    )
    result = process_source_deletions(
        conn,
        sheet_tab="Transaction Log",
        staging_table="stg_transaction_log",
        rows=_snapshot_rows(remaining_ids),
        load_id="load-002",
    )

    assert result.diff.newly_deleted_ids == ("sheet:Transaction Log:bbbbbbbbbbbbbbbb",)
    assert result.soft_deleted_count == 1

    deleted_flag = conn.execute(
        """
        SELECT is_deleted, deletion_reason, deleted_by_load_id
        FROM stg_transaction_log
        WHERE source_row_id = 'sheet:Transaction Log:bbbbbbbbbbbbbbbb'
        """
    ).fetchone()
    assert deleted_flag == (True, "source_removed", "load-002")


def test_reappearing_source_row_is_not_marked_deleted() -> None:
    conn = duckdb.connect(":memory:")
    _create_staging_table(conn)
    ids = ["sheet:Transaction Log:aaaaaaaaaaaaaaaa", "sheet:Transaction Log:bbbbbbbbbbbbbbbb"]
    reduced = ["sheet:Transaction Log:aaaaaaaaaaaaaaaa"]

    process_source_deletions(
        conn,
        sheet_tab="Transaction Log",
        staging_table="stg_transaction_log",
        rows=_snapshot_rows(ids),
        load_id="load-001",
    )
    process_source_deletions(
        conn,
        sheet_tab="Transaction Log",
        staging_table="stg_transaction_log",
        rows=_snapshot_rows(reduced),
        load_id="load-002",
    )
    process_source_deletions(
        conn,
        sheet_tab="Transaction Log",
        staging_table="stg_transaction_log",
        rows=_snapshot_rows(ids),
        load_id="load-003",
    )

    is_deleted = conn.execute(
        """
        SELECT is_deleted
        FROM stg_transaction_log
        WHERE source_row_id = 'sheet:Transaction Log:bbbbbbbbbbbbbbbb'
        """
    ).fetchone()
    assert is_deleted == (False,)
