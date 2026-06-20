"""Shared constants for Vegan Basket Analytics pipelines."""

from __future__ import annotations

SHEET_TAB_TRANSACTION_LOG = "Transaction Log"
SHEET_TAB_VENDOR_RATES = "Vendor Rates"
SHEET_TAB_CUSTOMER_RATES = "Customer Rates"

SOURCE_STAGING_TABLES: tuple[str, ...] = (
    "stg_transaction_log",
    "stg_vendor_rates",
    "stg_customer_rates",
)

DELETION_REASON_SOURCE_REMOVED = "source_removed"
