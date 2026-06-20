"""Stable source row identity for Google Sheet rows.

Row numbers shift when operators insert or delete rows in Google Sheets. Identity is
therefore derived from normalized business-column content, not row position alone.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any

FINGERPRINT_PREFIX_LEN = 16


def _normalize(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        trimmed = value.strip()
        return trimmed or None
    if isinstance(value, int | float | bool):
        return value
    if isinstance(value, dict):
        return {key: _normalize(item) for key, item in sorted(value.items())}
    if isinstance(value, list | tuple):
        return [_normalize(item) for item in value]
    return str(value)


def content_fingerprint(parts: dict[str, Any]) -> str:
    """Return a stable SHA-256 fingerprint for normalized row content."""
    normalized = _normalize(parts)
    payload = json.dumps(normalized, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def build_source_row_id(*, sheet_id: str, sheet_tab: str, parts: dict[str, Any]) -> str:
    """Build the canonical source_row_id used across staging and facts."""
    digest = content_fingerprint(parts)
    return f"{sheet_id}:{sheet_tab}:{digest[:FINGERPRINT_PREFIX_LEN]}"


@dataclass(frozen=True, slots=True)
class TransactionLogIdentity:
    """Identity fields for Transaction Log rows."""

    timestamp: datetime | None
    transaction_date_raw: date | None
    transaction_type: str | None
    vendor_name: str | None
    customer_name: str | None
    payment_rs: Decimal | int | float | None
    payment_mode: str | None
    mushroom_bulk_qty_kg: Decimal | int | float | None
    mushroom_pannet_qty_kg: Decimal | int | float | None
    mushroom_b_grade_qty_kg: Decimal | int | float | None
    baby_corn_qty_kg: Decimal | int | float | None
    lahsun_qty_kg: Decimal | int | float | None
    remarks: str | None

    def as_fingerprint_parts(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "transaction_date_raw": self.transaction_date_raw,
            "transaction_type": self.transaction_type,
            "vendor_name": self.vendor_name,
            "customer_name": self.customer_name,
            "payment_rs": self.payment_rs,
            "payment_mode": self.payment_mode,
            "mushroom_bulk_qty_kg": self.mushroom_bulk_qty_kg,
            "mushroom_pannet_qty_kg": self.mushroom_pannet_qty_kg,
            "mushroom_b_grade_qty_kg": self.mushroom_b_grade_qty_kg,
            "baby_corn_qty_kg": self.baby_corn_qty_kg,
            "lahsun_qty_kg": self.lahsun_qty_kg,
            "remarks": self.remarks,
        }

    def source_row_id(self, *, sheet_id: str, sheet_tab: str) -> str:
        return build_source_row_id(
            sheet_id=sheet_id,
            sheet_tab=sheet_tab,
            parts=self.as_fingerprint_parts(),
        )


@dataclass(frozen=True, slots=True)
class RateSheetIdentity:
    """Identity fields for Vendor Rates / Customer Rates rows."""

    effective_from: date | None
    counterparty_name: str | None
    mushroom_bulk_rate_rs: Decimal | int | float | None
    mushroom_pannet_rate_rs: Decimal | int | float | None
    mushroom_b_grade_rate_rs: Decimal | int | float | None
    baby_corn_rate_rs: Decimal | int | float | None
    lahsun_rate_rs: Decimal | int | float | None
    remarks: str | None

    def as_fingerprint_parts(self, *, counterparty_field: str) -> dict[str, Any]:
        return {
            "effective_from": self.effective_from,
            counterparty_field: self.counterparty_name,
            "mushroom_bulk_rate_rs": self.mushroom_bulk_rate_rs,
            "mushroom_pannet_rate_rs": self.mushroom_pannet_rate_rs,
            "mushroom_b_grade_rate_rs": self.mushroom_b_grade_rate_rs,
            "baby_corn_rate_rs": self.baby_corn_rate_rs,
            "lahsun_rate_rs": self.lahsun_rate_rs,
            "remarks": self.remarks,
        }

    def source_row_id(
        self,
        *,
        sheet_id: str,
        sheet_tab: str,
        counterparty_field: str,
    ) -> str:
        return build_source_row_id(
            sheet_id=sheet_id,
            sheet_tab=sheet_tab,
            parts=self.as_fingerprint_parts(counterparty_field=counterparty_field),
        )


def disambiguate_source_row_id(base_id: str, *, source_row_number: int) -> str:
    """Append row number when an identical-content collision is detected in one load."""
    return f"{base_id}:row{source_row_number}"
