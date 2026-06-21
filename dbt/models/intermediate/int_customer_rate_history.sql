with active_rates as (
    select *
    from {{ ref('stg_customer_rates') }}
    where coalesce(is_deleted, false) = false
),

unpivoted as (
    select
        source_row_id,
        effective_from,
        customer_name,
        customer_name_normalized,
        'mushroom_bulk' as product_code,
        mushroom_bulk_rate_rs as rate_rs
    from active_rates
    where mushroom_bulk_rate_rs is not null

    union all

    select
        source_row_id,
        effective_from,
        customer_name,
        customer_name_normalized,
        'mushroom_pannet' as product_code,
        mushroom_pannet_rate_rs as rate_rs
    from active_rates
    where mushroom_pannet_rate_rs is not null

    union all

    select
        source_row_id,
        effective_from,
        customer_name,
        customer_name_normalized,
        'mushroom_b_grade' as product_code,
        mushroom_b_grade_rate_rs as rate_rs
    from active_rates
    where mushroom_b_grade_rate_rs is not null

    union all

    select
        source_row_id,
        effective_from,
        customer_name,
        customer_name_normalized,
        'baby_corn' as product_code,
        baby_corn_rate_rs as rate_rs
    from active_rates
    where baby_corn_rate_rs is not null

    union all

    select
        source_row_id,
        effective_from,
        customer_name,
        customer_name_normalized,
        'lahsun' as product_code,
        lahsun_rate_rs as rate_rs
    from active_rates
    where lahsun_rate_rs is not null
)

select
    md5(source_row_id || ':' || product_code) as rate_history_id,
    source_row_id,
    effective_from,
    customer_name,
    customer_name_normalized,
    product_code,
    rate_rs
from unpivoted
