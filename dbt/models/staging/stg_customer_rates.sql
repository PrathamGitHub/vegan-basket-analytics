with lifecycle as (
    {{ source_lifecycle('Customer Rates') }}
),

typed as (
    select
        src.source_row_id,
        src.source_row_number,
        src.effective_from::date as effective_from,
        nullif(trim(src.customer_name), '') as customer_name,
        src.mushroom_bulk_rate_rs::decimal(10, 2) as mushroom_bulk_rate_rs,
        src.mushroom_pannet_rate_rs::decimal(10, 2) as mushroom_pannet_rate_rs,
        src.mushroom_b_grade_rate_rs::decimal(10, 2) as mushroom_b_grade_rate_rs,
        src.baby_corn_rate_rs::decimal(10, 2) as baby_corn_rate_rs,
        src.lahsun_rate_rs::decimal(10, 2) as lahsun_rate_rs,
        nullif(trim(src.remarks), '') as remarks
    from {{ source('raw', 'customer_rates') }} as src
)

select
    typed.source_row_id,
    typed.source_row_number,
    typed.effective_from,
    typed.customer_name,
    lower(trim(typed.customer_name)) as customer_name_normalized,
    typed.mushroom_bulk_rate_rs,
    typed.mushroom_pannet_rate_rs,
    typed.mushroom_b_grade_rate_rs,
    typed.baby_corn_rate_rs,
    typed.lahsun_rate_rs,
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
