"""Google Sheet header to raw-layer snake_case column mappings."""

from __future__ import annotations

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
