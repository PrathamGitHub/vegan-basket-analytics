with daily_customer_sales as (
    select
        transaction_date as report_date,
        customer_key,
        customer_name,
        sum(
            case
                when movement_type = 'customer_sale'
                    then quantity_kg
                else 0
            end
        )::decimal(12, 3) as sale_qty,
        sum(
            case
                when movement_type = 'customer_sale'
                    and rate_lookup_status = 'matched'
                    then line_value_rs
                else 0
            end
        )::decimal(14, 2) as sale_amount
    from {{ ref('fact_inventory_movement') }}
    where customer_key is not null
    group by transaction_date, customer_key, customer_name
),

daily_customer_payments as (
    select
        transaction_date as report_date,
        customer_key,
        customer_name,
        sum(amount_rs)::decimal(14, 2) as payment_received
    from {{ ref('fact_payment') }}
    where customer_key is not null
      and payment_type in ('customer_collection', 'customer_collection_refund')
    group by transaction_date, customer_key, customer_name
),

customers as (
    select
        customer_key,
        customer_name
    from {{ ref('dim_customer') }}
),

spine as (
    select date_key as report_date
    from {{ ref('dim_date') }}
),

grid as (
    select
        spine.report_date,
        customers.customer_key,
        customers.customer_name
    from spine
    cross join customers
),

filled as (
    select
        grid.report_date,
        grid.customer_key,
        grid.customer_name,
        coalesce(daily_customer_sales.sale_qty, 0) as sale_qty,
        coalesce(daily_customer_sales.sale_amount, 0) as sale_amount,
        coalesce(daily_customer_payments.payment_received, 0) as payment_received
    from grid
    left join daily_customer_sales
        on grid.report_date = daily_customer_sales.report_date
        and grid.customer_key = daily_customer_sales.customer_key
    left join daily_customer_payments
        on grid.report_date = daily_customer_payments.report_date
        and grid.customer_key = daily_customer_payments.customer_key
),

with_cumulative as (
    select
        *,
        sum(sale_amount) over (
            partition by customer_key
            order by report_date
            rows between unbounded preceding and current row
        )::decimal(14, 2) as lifetime_sale_amount,
        sum(payment_received) over (
            partition by customer_key
            order by report_date
            rows between unbounded preceding and current row
        )::decimal(14, 2) as lifetime_payment_received,
        sum(sale_amount - payment_received) over (
            partition by customer_key
            order by report_date
            rows between unbounded preceding and current row
        )::decimal(14, 2) as receivable_outstanding
    from filled
),

ranked as (
    select
        *,
        dense_rank() over (
            partition by report_date
            order by sale_amount desc, customer_name asc
        ) as sale_amount_rank,
        dense_rank() over (
            partition by report_date
            order by receivable_outstanding desc, customer_name asc
        ) as receivable_outstanding_rank,
        dense_rank() over (
            partition by report_date
            order by lifetime_sale_amount desc, customer_name asc
        ) as lifetime_sale_amount_rank
    from with_cumulative
)

select
    report_date,
    customer_key,
    customer_name,
    sale_qty,
    sale_amount,
    payment_received,
    lifetime_sale_amount,
    lifetime_payment_received,
    receivable_outstanding,
    sale_amount_rank,
    receivable_outstanding_rank,
    lifetime_sale_amount_rank,
    {{ calendar_columns('report_date') }}
from ranked
