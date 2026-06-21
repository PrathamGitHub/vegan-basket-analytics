"""Google Sheet header to raw-layer snake_case column mappings."""

from __future__ import annotations

DECIMAL_COLUMN = {"data_type": "decimal"}
TEXT_COLUMN = {"data_type": "text"}
TIMESTAMP_COLUMN = {"data_type": "timestamp"}
DATE_COLUMN = {"data_type": "date"}
INTEGER_COLUMN = {"data_type": "bigint"}

TRANSACTIONS_DLT_COLUMNS: dict[str, dict[str, object]] = {
    "timestamp": TIMESTAMP_COLUMN,
    "transaction_date_raw": DATE_COLUMN,
    "transaction_type": TEXT_COLUMN,
    "vendor_name": TEXT_COLUMN,
    "customer_name": TEXT_COLUMN,
    "payment_rs": DECIMAL_COLUMN,
    "payment_mode": TEXT_COLUMN,
    "mushroom_bulk_qty_kg": DECIMAL_COLUMN,
    "mushroom_pannet_qty_kg": DECIMAL_COLUMN,
    "mushroom_b_grade_qty_kg": DECIMAL_COLUMN,
    "baby_corn_qty_kg": DECIMAL_COLUMN,
    "lahsun_qty_kg": DECIMAL_COLUMN,
    "remarks": TEXT_COLUMN,
    "source_row_id": TEXT_COLUMN,
    "source_row_number": INTEGER_COLUMN,
}

RATE_DLT_COLUMNS: dict[str, dict[str, object]] = {
    "effective_from": DATE_COLUMN,
    "mushroom_bulk_rate_rs": DECIMAL_COLUMN,
    "mushroom_pannet_rate_rs": DECIMAL_COLUMN,
    "mushroom_b_grade_rate_rs": DECIMAL_COLUMN,
    "baby_corn_rate_rs": DECIMAL_COLUMN,
    "lahsun_rate_rs": DECIMAL_COLUMN,
    "remarks": TEXT_COLUMN,
    "source_row_id": TEXT_COLUMN,
    "source_row_number": INTEGER_COLUMN,
}

VENDOR_RATES_DLT_COLUMNS: dict[str, dict[str, object]] = {
    **RATE_DLT_COLUMNS,
    "vendor_name": TEXT_COLUMN,
}

CUSTOMER_RATES_DLT_COLUMNS: dict[str, dict[str, object]] = {
    **RATE_DLT_COLUMNS,
    "customer_name": TEXT_COLUMN,
}

TRANSACTION_LOG_COLUMNS: dict[str, str] = {
    "Timestamp": "timestamp",
    "Transaction Date (if not same as today)": "transaction_date_raw",
    "Transaction Type": "transaction_type",
    "Vendor Name": "vendor_name",
    "Customer Name": "customer_name",
    "Payment (Rs)": "payment_rs",
    "Payment Mode": "payment_mode",
    "Mushroom Bulk Qty (kg)": "mushroom_bulk_qty_kg",
    "Mushroom Pannet Qty (kg)": "mushroom_pannet_qty_kg",
    "Mushroom B Grade Qty (kg)": "mushroom_b_grade_qty_kg",
    "Baby Corn Qty (kg)": "baby_corn_qty_kg",
    "Lahsun Qty (kg)": "lahsun_qty_kg",
    "Remarks": "remarks",
}

VENDOR_RATES_COLUMNS: dict[str, str] = {
    "Effective From Date": "effective_from",
    "Vendor Name": "vendor_name",
    "Mushroom Bulk Rate (Rs)": "mushroom_bulk_rate_rs",
    "Mushroom Pannet Rate (Rs)": "mushroom_pannet_rate_rs",
    "Mushroom B Grade Rate (Rs)": "mushroom_b_grade_rate_rs",
    "Baby Corn Rate (Rs)": "baby_corn_rate_rs",
    "Lahsun Rate (Rs)": "lahsun_rate_rs",
    "Remarks": "remarks",
}

CUSTOMER_RATES_COLUMNS: dict[str, str] = {
    "Effective From Date": "effective_from",
    "Customer Name": "customer_name",
    "Mushroom Bulk Rate (Rs)": "mushroom_bulk_rate_rs",
    "Mushroom Pannet Rate (Rs)": "mushroom_pannet_rate_rs",
    "Mushroom B Grade Rate (Rs)": "mushroom_b_grade_rate_rs",
    "Baby Corn Rate (Rs)": "baby_corn_rate_rs",
    "Lahsun Rate (Rs)": "lahsun_rate_rs",
    "Remarks": "remarks",
}

RAW_TABLE_DDL: dict[str, dict[str, str]] = {
    "transactions": {
        "timestamp": "TIMESTAMP",
        "transaction_date_raw": "DATE",
        "transaction_type": "VARCHAR",
        "vendor_name": "VARCHAR",
        "customer_name": "VARCHAR",
        "payment_rs": "DECIMAL(12,2)",
        "payment_mode": "VARCHAR",
        "mushroom_bulk_qty_kg": "DECIMAL(10,3)",
        "mushroom_pannet_qty_kg": "DECIMAL(10,3)",
        "mushroom_b_grade_qty_kg": "DECIMAL(10,3)",
        "baby_corn_qty_kg": "DECIMAL(10,3)",
        "lahsun_qty_kg": "DECIMAL(10,3)",
        "remarks": "VARCHAR",
        "source_row_id": "VARCHAR",
        "source_row_number": "BIGINT",
    },
    "vendor_rates": {
        "effective_from": "DATE",
        "vendor_name": "VARCHAR",
        "mushroom_bulk_rate_rs": "DECIMAL(10,2)",
        "mushroom_pannet_rate_rs": "DECIMAL(10,2)",
        "mushroom_b_grade_rate_rs": "DECIMAL(10,2)",
        "baby_corn_rate_rs": "DECIMAL(10,2)",
        "lahsun_rate_rs": "DECIMAL(10,2)",
        "remarks": "VARCHAR",
        "source_row_id": "VARCHAR",
        "source_row_number": "BIGINT",
    },
    "customer_rates": {
        "effective_from": "DATE",
        "customer_name": "VARCHAR",
        "mushroom_bulk_rate_rs": "DECIMAL(10,2)",
        "mushroom_pannet_rate_rs": "DECIMAL(10,2)",
        "mushroom_b_grade_rate_rs": "DECIMAL(10,2)",
        "baby_corn_rate_rs": "DECIMAL(10,2)",
        "lahsun_rate_rs": "DECIMAL(10,2)",
        "remarks": "VARCHAR",
        "source_row_id": "VARCHAR",
        "source_row_number": "BIGINT",
    },
}
