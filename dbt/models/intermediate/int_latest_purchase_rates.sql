with ranked_rates as (
    select
        rates.product_code,
        rates.rate_rs,
        row_number() over (
            partition by rates.product_code
            order by rates.effective_from desc, rates.rate_rs desc
        ) as rate_rank
    from {{ ref('int_vendor_rate_history') }} as rates
    inner join {{ ref('stg_vendor_rates') }} as staging
        on rates.source_row_id = staging.source_row_id
    where coalesce(staging.is_deleted, false) = false
)

select
    product_code,
    rate_rs as latest_purchase_rate_rs
from ranked_rates
where rate_rank = 1
