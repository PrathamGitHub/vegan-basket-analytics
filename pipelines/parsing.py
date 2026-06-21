"""Parse Google Sheet cell strings into typed raw-layer values."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from typing import Any
from zoneinfo import ZoneInfo

DATE_FORMATS = ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y")
TIMESTAMP_FORMATS = (
    "%d/%m/%Y %H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%dT%H:%M:%S%z",
)


def normalize_string(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def parse_date(value: Any) -> date | None:
    text = normalize_string(value)
    if text is None:
        return None
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    msg = f"Unable to parse date value: {value!r}"
    raise ValueError(msg)


def parse_timestamp(value: Any, *, timezone: str = "Asia/Kolkata") -> datetime | None:
    text = normalize_string(value)
    if text is None:
        return None
    for fmt in TIMESTAMP_FORMATS:
        try:
            parsed = datetime.strptime(text, fmt)
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=ZoneInfo(timezone))
            return parsed.astimezone(UTC)
        except ValueError:
            continue
    msg = f"Unable to parse timestamp value: {value!r}"
    raise ValueError(msg)


def parse_decimal(value: Any) -> Decimal | None:
    text = normalize_string(value)
    if text is None:
        return None
    normalized = text.replace(",", "")
    try:
        return Decimal(normalized)
    except InvalidOperation as exc:
        msg = f"Unable to parse decimal value: {value!r}"
        raise ValueError(msg) from exc


def is_blank_row(values: list[Any]) -> bool:
    return all(normalize_string(value) is None for value in values)
