with lifecycle as (
    {{ source_lifecycle('Transaction Log') }}
),

typed as (
    select
        src.source_row_id,
        src.source_row_number,
        src.timestamp,
        src.transaction_date_raw,
        {{ normalize_transaction_type('src.transaction_type') }} as transaction_type,
        nullif(trim(src.vendor_name), '') as vendor_name,
        nullif(trim(src.customer_name), '') as customer_name,
        coalesce(src.payment_rs, 0)::decimal(12, 2) as payment_rs,
        case
            when coalesce(src.payment_rs, 0) != 0 and nullif(trim(src.payment_mode), '') is null
            then 'Cash'
            else nullif(trim(src.payment_mode), '')
        end as payment_mode,
        coalesce(src.mushroom_bulk_qty_kg, 0)::decimal(10, 3) as mushroom_bulk_qty_kg,
        coalesce(src.mushroom_pannet_qty_kg, 0)::decimal(10, 3) as mushroom_pannet_qty_kg,
        coalesce(src.mushroom_b_grade_qty_kg, 0)::decimal(10, 3) as mushroom_b_grade_qty_kg,
        coalesce(src.baby_corn_qty_kg, 0)::decimal(10, 3) as baby_corn_qty_kg,
        coalesce(src.lahsun_qty_kg, 0)::decimal(10, 3) as lahsun_qty_kg,
        nullif(trim(src.remarks), '') as remarks
    from {{ source('raw', 'transactions') }} as src
)

select
    typed.source_row_id,
    typed.source_row_number,
    typed.timestamp,
    typed.transaction_date_raw,
    {{ resolve_transaction_date('typed.timestamp', 'typed.transaction_date_raw') }}
        as resolved_transaction_date,
    typed.transaction_type,
    typed.vendor_name,
    lower(trim(typed.vendor_name)) as vendor_name_normalized,
    typed.customer_name,
    lower(trim(typed.customer_name)) as customer_name_normalized,
    typed.payment_rs,
    typed.payment_mode,
    typed.mushroom_bulk_qty_kg,
    typed.mushroom_pannet_qty_kg,
    typed.mushroom_b_grade_qty_kg,
    typed.baby_corn_qty_kg,
    typed.lahsun_qty_kg,
    (
        typed.mushroom_bulk_qty_kg
        + typed.mushroom_pannet_qty_kg
        + typed.mushroom_b_grade_qty_kg
        + typed.baby_corn_qty_kg
        + typed.lahsun_qty_kg
    )::decimal(10, 3) as total_qty_kg,
    typed.remarks,
    coalesce(not lifecycle.is_present, false) as is_deleted,
    lifecycle.deleted_at,
    lifecycle.deletion_reason,
    lifecycle.last_seen_load_id,
    lifecycle.last_seen_at,
    current_timestamp as staged_at
from typed
left join lifecycle
    on typed.source_row_id = lifecycle.source_row_id
