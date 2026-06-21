with vendor_names as (
    select
        vendor_name_normalized,
        min(vendor_name) as vendor_name
    from (
        select
            vendor_name,
            vendor_name_normalized
        from {{ ref('stg_transaction_log') }}
        where vendor_name is not null

        union all

        select
            vendor_name,
            lower(trim(vendor_name)) as vendor_name_normalized
        from {{ ref('stg_vendor_rates') }}
        where vendor_name is not null
    ) as names
    group by vendor_name_normalized
)

select
    md5(vendor_name_normalized) as vendor_key,
    vendor_name,
    vendor_name_normalized
from vendor_names
