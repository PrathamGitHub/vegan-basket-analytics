"""Shared constants for Vegan Basket Analytics pipelines."""

from __future__ import annotations

SHEET_TAB_TRANSACTION_LOG = "Transaction Log"
SHEET_TAB_VENDOR_RATES = "Vendor Rates"
SHEET_TAB_CUSTOMER_RATES = "Customer Rates"

RAW_TABLE_TRANSACTIONS = "transactions"
RAW_TABLE_VENDOR_RATES = "vendor_rates"
RAW_TABLE_CUSTOMER_RATES = "customer_rates"

RAW_TABLES: tuple[str, ...] = (
    RAW_TABLE_TRANSACTIONS,
    RAW_TABLE_VENDOR_RATES,
    RAW_TABLE_CUSTOMER_RATES,
)

SOURCE_STAGING_TABLES: tuple[str, ...] = (
    "stg_transaction_log",
    "stg_vendor_rates",
    "stg_customer_rates",
)

DELETION_REASON_SOURCE_REMOVED = "source_removed"
