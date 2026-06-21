with active_transactions as (
    select *
    from {{ ref('stg_transaction_log') }}
    where coalesce(is_deleted, false) = false
),

known_vendors as (
    select distinct vendor_name_normalized as name_normalized
    from {{ ref('stg_vendor_rates') }}
    where coalesce(is_deleted, false) = false
      and vendor_name_normalized is not null
),

known_customers as (
    select distinct customer_name_normalized as name_normalized
    from {{ ref('stg_customer_rates') }}
    where coalesce(is_deleted, false) = false
      and customer_name_normalized is not null
),

missing_rate_rows as (
    select distinct source_row_id
    from {{ ref('int_transaction_items') }}
    where rate_lookup_status = 'missing_rate'
),

ist_today as (
    select (current_timestamp at time zone 'UTC' at time zone '{{ var("timezone") }}')::date as today
),

violations as (
    select
        t.source_row_id,
        'quality_unknown_vendor' as check_id,
        'Unknown vendor' as check_name,
        'warning' as severity,
        'Vendor not found in Vendor Rates sheet' as detail_message,
        null::varchar as sub_check
    from active_transactions as t
    where t.transaction_type = 'Purchase'
      and t.vendor_name_normalized is not null
      and t.vendor_name_normalized not in (select name_normalized from known_vendors)

    union all

    select
        t.source_row_id,
        'quality_unknown_customer',
        'Unknown customer',
        'warning',
        'Customer not found in Customer Rates sheet',
        null
    from active_transactions as t
    where t.transaction_type = 'Sale'
      and t.customer_name_normalized is not null
      and t.customer_name_normalized not in (select name_normalized from known_customers)

    union all

    select
        t.source_row_id,
        'quality_missing_rate',
        'Missing rate',
        'warning',
        'Counterparty exists in rates sheet but no applicable rate for transaction date/product',
        null
    from active_transactions as t
    inner join missing_rate_rows as mr
        on t.source_row_id = mr.source_row_id

    union all

    select
        t.source_row_id,
        'quality_future_transaction_date',
        'Future transaction date',
        'warning',
        'Resolved transaction date is after today (IST)',
        null
    from active_transactions as t
    cross join ist_today
    where t.resolved_transaction_date > ist_today.today

    union all

    select
        t.source_row_id,
        'quality_invalid_transaction_type',
        'Invalid transaction type',
        'warning',
        'Transaction type must be Purchase or Sale',
        null
    from active_transactions as t
    where t.transaction_type is null
       or t.transaction_type not in ('Purchase', 'Sale')

    union all

    select
        t.source_row_id,
        'quality_invalid_payment_mode',
        'Invalid payment mode',
        'warning',
        'Payment mode must be Cash or Online when payment is non-zero',
        null
    from active_transactions as t
    where t.payment_rs != 0
      and (
          t.payment_mode is null
          or t.payment_mode not in ('Cash', 'Online')
      )

    union all

    select
        t.source_row_id,
        'quality_negative_quantity',
        'Negative quantity',
        'warning',
        'Product quantity cannot be negative',
        null
    from active_transactions as t
    where t.mushroom_bulk_qty_kg < 0
       or t.mushroom_pannet_qty_kg < 0
       or t.mushroom_b_grade_qty_kg < 0
       or t.baby_corn_qty_kg < 0
       or t.lahsun_qty_kg < 0

    union all

    select
        t.source_row_id,
        'quality_negative_payment',
        'Negative payment',
        'warning',
        'Negative payment indicates refund or adjustment',
        null
    from active_transactions as t
    where t.payment_rs < 0

    union all

    select
        t.source_row_id,
        'quality_suspicious_business_event',
        'Suspicious business event combination',
        'warning',
        'Both vendor and customer are populated on the same row',
        'both_counterparties_populated'
    from active_transactions as t
    where t.vendor_name is not null
      and t.customer_name is not null

    union all

    select
        t.source_row_id,
        'quality_suspicious_business_event',
        'Suspicious business event combination',
        'warning',
        'Vendor name populated on a Sale transaction',
        'vendor_on_sale'
    from active_transactions as t
    where t.transaction_type = 'Sale'
      and t.vendor_name is not null

    union all

    select
        t.source_row_id,
        'quality_suspicious_business_event',
        'Suspicious business event combination',
        'warning',
        'Customer name populated on a Purchase transaction',
        'customer_on_purchase'
    from active_transactions as t
    where t.transaction_type = 'Purchase'
      and t.customer_name is not null

    union all

    select
        t.source_row_id,
        'quality_suspicious_business_event',
        'Suspicious business event combination',
        'warning',
        'Row has no inventory movement and no payment activity',
        'noop_row'
    from active_transactions as t
    where t.total_qty_kg = 0
      and t.payment_rs = 0
)

select
    md5(
        v.source_row_id
        || ':'
        || v.check_id
        || ':'
        || coalesce(v.sub_check, '')
    ) as validation_id,
    v.source_row_id,
    t.source_row_number,
    v.check_id,
    v.check_name,
    v.severity,
    v.detail_message,
    v.sub_check,
    t.resolved_transaction_date as transaction_date,
    t.transaction_type,
    t.vendor_name,
    t.customer_name,
    t.payment_rs,
    t.payment_mode,
    t.total_qty_kg,
    current_timestamp as validated_at
from violations as v
inner join active_transactions as t
    on v.source_row_id = t.source_row_id
