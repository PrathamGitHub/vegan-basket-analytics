with customer_names as (
    select
        customer_name_normalized,
        min(customer_name) as customer_name
    from (
        select
            customer_name,
            customer_name_normalized
        from {{ ref('stg_transaction_log') }}
        where customer_name is not null

        union all

        select
            customer_name,
            lower(trim(customer_name)) as customer_name_normalized
        from {{ ref('stg_customer_rates') }}
        where customer_name is not null
    ) as names
    group by customer_name_normalized
)

select
    md5(customer_name_normalized) as customer_key,
    customer_name,
    customer_name_normalized
from customer_names
