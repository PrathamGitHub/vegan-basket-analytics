"""Tests for Google Sheet value parsing."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from pipelines.parsing import (
    is_blank_row,
    normalize_string,
    parse_date,
    parse_decimal,
    parse_timestamp,
)


def test_normalize_string_trims_and_nullifies_blank() -> None:
    assert normalize_string("  hello  ") == "hello"
    assert normalize_string("") is None
    assert normalize_string(None) is None


def test_parse_date_supports_dd_mm_yyyy() -> None:
    assert parse_date("18/06/2026") == date(2026, 6, 18)
    assert parse_date("2026-06-18") == date(2026, 6, 18)


def test_parse_timestamp_converts_ist_to_utc() -> None:
    parsed = parse_timestamp("20/06/2026 12:24:08", timezone="Asia/Kolkata")
    assert parsed == datetime(2026, 6, 20, 6, 54, 8, tzinfo=UTC)


def test_parse_decimal_strips_commas() -> None:
    assert parse_decimal("1,000.00") == Decimal("1000.00")
    assert parse_decimal("") is None


def test_parse_date_raises_on_invalid_value() -> None:
    with pytest.raises(ValueError, match="Unable to parse date"):
        parse_date("not-a-date")


def test_is_blank_row() -> None:
    assert is_blank_row(["", "  ", None])
    assert not is_blank_row(["", "value"])
