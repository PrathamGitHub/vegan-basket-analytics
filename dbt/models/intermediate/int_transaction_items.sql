with active_transactions as (
    select *
    from {{ ref('stg_transaction_log') }}
    where coalesce(is_deleted, false) = false
      and total_qty_kg > 0
),

unpivoted as (
    select
        source_row_id,
        source_row_number,
        timestamp,
        resolved_transaction_date,
        transaction_type,
        vendor_name,
        vendor_name_normalized,
        customer_name,
        customer_name_normalized,
        remarks,
        'mushroom_bulk' as product_code,
        mushroom_bulk_qty_kg as quantity_kg
    from active_transactions
    where mushroom_bulk_qty_kg > 0

    union all

    select
        source_row_id,
        source_row_number,
        timestamp,
        resolved_transaction_date,
        transaction_type,
        vendor_name,
        vendor_name_normalized,
        customer_name,
        customer_name_normalized,
        remarks,
        'mushroom_pannet' as product_code,
        mushroom_pannet_qty_kg as quantity_kg
    from active_transactions
    where mushroom_pannet_qty_kg > 0

    union all

    select
        source_row_id,
        source_row_number,
        timestamp,
        resolved_transaction_date,
        transaction_type,
        vendor_name,
        vendor_name_normalized,
        customer_name,
        customer_name_normalized,
        remarks,
        'mushroom_b_grade' as product_code,
        mushroom_b_grade_qty_kg as quantity_kg
    from active_transactions
    where mushroom_b_grade_qty_kg > 0

    union all

    select
        source_row_id,
        source_row_number,
        timestamp,
        resolved_transaction_date,
        transaction_type,
        vendor_name,
        vendor_name_normalized,
        customer_name,
        customer_name_normalized,
        remarks,
        'baby_corn' as product_code,
        baby_corn_qty_kg as quantity_kg
    from active_transactions
    where baby_corn_qty_kg > 0

    union all

    select
        source_row_id,
        source_row_number,
        timestamp,
        resolved_transaction_date,
        transaction_type,
        vendor_name,
        vendor_name_normalized,
        customer_name,
        customer_name_normalized,
        remarks,
        'lahsun' as product_code,
        lahsun_qty_kg as quantity_kg
    from active_transactions
    where lahsun_qty_kg > 0
),

classified as (
    select
        *,
        case
            when transaction_type = 'Purchase' then 'inventory_purchase'
            when transaction_type = 'Sale' then 'customer_sale'
        end as business_event_type
    from unpivoted
),

ranked_vendor_rates as (
    select
        lines.source_row_id,
        lines.product_code,
        rates.effective_from,
        rates.rate_rs,
        row_number() over (
            partition by lines.source_row_id, lines.product_code
            order by rates.effective_from desc
        ) as rate_rank
    from classified as lines
    inner join {{ ref('int_vendor_rate_history') }} as rates
        on lines.transaction_type = 'Purchase'
        and lines.vendor_name_normalized = rates.vendor_name_normalized
        and lines.product_code = rates.product_code
        and rates.effective_from <= lines.resolved_transaction_date
),

ranked_customer_rates as (
    select
        lines.source_row_id,
        lines.product_code,
        rates.effective_from,
        rates.rate_rs,
        row_number() over (
            partition by lines.source_row_id, lines.product_code
            order by rates.effective_from desc
        ) as rate_rank
    from classified as lines
    inner join {{ ref('int_customer_rate_history') }} as rates
        on lines.transaction_type = 'Sale'
        and lines.customer_name_normalized = rates.customer_name_normalized
        and lines.product_code = rates.product_code
        and rates.effective_from <= lines.resolved_transaction_date
),

with_rates as (
    select
        lines.source_row_id,
        lines.source_row_number,
        lines.timestamp,
        lines.resolved_transaction_date as transaction_date,
        lines.transaction_type,
        lines.business_event_type,
        lines.vendor_name,
        lines.customer_name,
        lines.product_code,
        lines.quantity_kg,
        lines.remarks,
        coalesce(vendor_rates.effective_from, customer_rates.effective_from) as rate_effective_from,
        coalesce(vendor_rates.rate_rs, customer_rates.rate_rs) as rate_rs,
        case
            when lines.transaction_type = 'Purchase' and lines.vendor_name is null
                then 'missing_counterparty'
            when lines.transaction_type = 'Sale' and lines.customer_name is null
                then 'missing_counterparty'
            when coalesce(vendor_rates.rate_rs, customer_rates.rate_rs) is null
                then 'missing_rate'
            else 'matched'
        end as rate_lookup_status
    from classified as lines
    left join ranked_vendor_rates as vendor_rates
        on lines.source_row_id = vendor_rates.source_row_id
        and lines.product_code = vendor_rates.product_code
        and vendor_rates.rate_rank = 1
    left join ranked_customer_rates as customer_rates
        on lines.source_row_id = customer_rates.source_row_id
        and lines.product_code = customer_rates.product_code
        and customer_rates.rate_rank = 1
)

select
    md5(source_row_id || ':' || product_code) as transaction_item_id,
    source_row_id,
    source_row_number,
    timestamp as source_timestamp,
    transaction_date,
    transaction_type,
    business_event_type,
    vendor_name,
    customer_name,
    product_code,
    quantity_kg,
    rate_effective_from,
    rate_rs,
    (quantity_kg * rate_rs)::decimal(12, 2) as line_value_rs,
    rate_lookup_status,
    remarks
from with_rates
