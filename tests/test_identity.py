"""Tests for stable source row identity."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

from pipelines.identity import (
    TransactionLogIdentity,
    build_source_row_id,
    content_fingerprint,
    disambiguate_source_row_id,
)


def test_content_fingerprint_is_stable() -> None:
    parts = {"timestamp": "2026-03-01T10:00:00", "payment_rs": "100.00"}
    assert content_fingerprint(parts) == content_fingerprint(parts)


def test_source_row_id_ignores_row_number() -> None:
    identity = TransactionLogIdentity(
        timestamp=datetime(2026, 3, 1, 10, 0, tzinfo=UTC),
        transaction_date_raw=None,
        transaction_type="Purchase",
        vendor_name="Vendor A",
        customer_name=None,
        payment_rs=Decimal("500.00"),
        payment_mode="Cash",
        mushroom_bulk_qty_kg=Decimal("10.000"),
        mushroom_pannet_qty_kg=Decimal("0"),
        mushroom_b_grade_qty_kg=Decimal("0"),
        baby_corn_qty_kg=Decimal("0"),
        lahsun_qty_kg=Decimal("0"),
        remarks=None,
    )
    row_id_a = identity.source_row_id(sheet_id="sheet", sheet_tab="Transaction Log")
    row_id_b = identity.source_row_id(sheet_id="sheet", sheet_tab="Transaction Log")
    assert row_id_a == row_id_b
    assert row_id_a.startswith("sheet:Transaction Log:")


def test_source_row_id_changes_when_business_content_changes() -> None:
    base = TransactionLogIdentity(
        timestamp=datetime(2026, 3, 1, 10, 0, tzinfo=UTC),
        transaction_date_raw=None,
        transaction_type="Sale",
        vendor_name=None,
        customer_name="Customer A",
        payment_rs=Decimal("300.00"),
        payment_mode="Online",
        mushroom_bulk_qty_kg=Decimal("0"),
        mushroom_pannet_qty_kg=Decimal("5.000"),
        mushroom_b_grade_qty_kg=Decimal("0"),
        baby_corn_qty_kg=Decimal("0"),
        lahsun_qty_kg=Decimal("0"),
        remarks="",
    )
    edited = TransactionLogIdentity(
        timestamp=base.timestamp,
        transaction_date_raw=base.transaction_date_raw,
        transaction_type=base.transaction_type,
        vendor_name=base.vendor_name,
        customer_name=base.customer_name,
        payment_rs=Decimal("350.00"),
        payment_mode=base.payment_mode,
        mushroom_bulk_qty_kg=base.mushroom_bulk_qty_kg,
        mushroom_pannet_qty_kg=base.mushroom_pannet_qty_kg,
        mushroom_b_grade_qty_kg=base.mushroom_b_grade_qty_kg,
        baby_corn_qty_kg=base.baby_corn_qty_kg,
        lahsun_qty_kg=base.lahsun_qty_kg,
        remarks=base.remarks,
    )
    assert base.source_row_id(
        sheet_id="sheet", sheet_tab="Transaction Log"
    ) != edited.source_row_id(
        sheet_id="sheet",
        sheet_tab="Transaction Log",
    )


def test_disambiguate_source_row_id_for_collisions() -> None:
    base = build_source_row_id(sheet_id="sheet", sheet_tab="Transaction Log", parts={"a": 1})
    assert disambiguate_source_row_id(base, source_row_number=12) == f"{base}:row12"
