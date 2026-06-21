with daily_vendor_purchases as (
    select
        transaction_date as report_date,
        vendor_key,
        vendor_name,
        sum(
            case
                when movement_type = 'inventory_purchase'
                    then quantity_kg
                else 0
            end
        )::decimal(12, 3) as purchase_qty,
        sum(
            case
                when movement_type = 'inventory_purchase'
                    and rate_lookup_status = 'matched'
                    then line_value_rs
                else 0
            end
        )::decimal(14, 2) as purchase_amount
    from {{ ref('fact_inventory_movement') }}
    where vendor_key is not null
    group by transaction_date, vendor_key, vendor_name
),

daily_vendor_payments as (
    select
        transaction_date as report_date,
        vendor_key,
        vendor_name,
        sum(amount_rs)::decimal(14, 2) as payment_paid
    from {{ ref('fact_payment') }}
    where vendor_key is not null
      and payment_type in ('vendor_payment', 'vendor_payment_refund')
    group by transaction_date, vendor_key, vendor_name
),

vendors as (
    select
        vendor_key,
        vendor_name
    from {{ ref('dim_vendor') }}
),

spine as (
    select date_key as report_date
    from {{ ref('dim_date') }}
),

grid as (
    select
        spine.report_date,
        vendors.vendor_key,
        vendors.vendor_name
    from spine
    cross join vendors
),

filled as (
    select
        grid.report_date,
        grid.vendor_key,
        grid.vendor_name,
        coalesce(daily_vendor_purchases.purchase_qty, 0) as purchase_qty,
        coalesce(daily_vendor_purchases.purchase_amount, 0) as purchase_amount,
        coalesce(daily_vendor_payments.payment_paid, 0) as payment_paid
    from grid
    left join daily_vendor_purchases
        on grid.report_date = daily_vendor_purchases.report_date
        and grid.vendor_key = daily_vendor_purchases.vendor_key
    left join daily_vendor_payments
        on grid.report_date = daily_vendor_payments.report_date
        and grid.vendor_key = daily_vendor_payments.vendor_key
),

with_cumulative as (
    select
        *,
        sum(purchase_amount) over (
            partition by vendor_key
            order by report_date
            rows between unbounded preceding and current row
        )::decimal(14, 2) as lifetime_purchase_amount,
        sum(payment_paid) over (
            partition by vendor_key
            order by report_date
            rows between unbounded preceding and current row
        )::decimal(14, 2) as lifetime_payment_paid,
        sum(purchase_amount - payment_paid) over (
            partition by vendor_key
            order by report_date
            rows between unbounded preceding and current row
        )::decimal(14, 2) as payable_outstanding
    from filled
),

ranked as (
    select
        *,
        dense_rank() over (
            partition by report_date
            order by purchase_amount desc, vendor_name asc
        ) as purchase_amount_rank,
        dense_rank() over (
            partition by report_date
            order by payable_outstanding desc, vendor_name asc
        ) as payable_outstanding_rank,
        dense_rank() over (
            partition by report_date
            order by lifetime_purchase_amount desc, vendor_name asc
        ) as lifetime_purchase_amount_rank
    from with_cumulative
)

select
    report_date,
    vendor_key,
    vendor_name,
    purchase_qty,
    purchase_amount,
    payment_paid,
    lifetime_purchase_amount,
    lifetime_payment_paid,
    payable_outstanding,
    purchase_amount_rank,
    payable_outstanding_rank,
    lifetime_purchase_amount_rank,
    {{ calendar_columns('report_date') }}
from ranked
