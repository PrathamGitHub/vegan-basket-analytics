with daily_activity as (
    select
        coalesce(inventory.report_date, payments.report_date) as report_date,
        coalesce(inventory.purchase_qty, 0) as purchase_qty,
        coalesce(inventory.purchase_amount, 0) as purchase_amount,
        coalesce(inventory.unvalued_purchase_amount, 0) as unvalued_purchase_amount,
        coalesce(inventory.sale_qty, 0) as sale_qty,
        coalesce(inventory.sale_amount, 0) as sale_amount,
        coalesce(inventory.unvalued_sale_amount, 0) as unvalued_sale_amount,
        coalesce(payments.payment_received, 0) as payment_received,
        coalesce(payments.payment_paid, 0) as payment_paid
    from {{ ref('int_daily_inventory_activity') }} as inventory
    full outer join {{ ref('int_daily_payment_activity') }} as payments
        on inventory.report_date = payments.report_date
),

spine as (
    select date_key as report_date
    from {{ ref('dim_date') }}
),

filled as (
    select
        spine.report_date,
        coalesce(daily_activity.purchase_qty, 0) as purchase_qty,
        coalesce(daily_activity.purchase_amount, 0) as purchase_amount,
        coalesce(daily_activity.unvalued_purchase_amount, 0) as unvalued_purchase_amount,
        coalesce(daily_activity.sale_qty, 0) as sale_qty,
        coalesce(daily_activity.sale_amount, 0) as sale_amount,
        coalesce(daily_activity.unvalued_sale_amount, 0) as unvalued_sale_amount,
        coalesce(daily_activity.payment_received, 0) as payment_received,
        coalesce(daily_activity.payment_paid, 0) as payment_paid
    from spine
    left join daily_activity
        on spine.report_date = daily_activity.report_date
),

with_balances as (
    select
        *,
        sum(sale_amount - payment_received) over (
            order by report_date
            rows between unbounded preceding and current row
        )::decimal(14, 2) as receivable_outstanding,
        sum(purchase_amount - payment_paid) over (
            order by report_date
            rows between unbounded preceding and current row
        )::decimal(14, 2) as payable_outstanding
    from filled
)

select
    report_date,
    purchase_qty,
    purchase_amount,
    unvalued_purchase_amount,
    sale_qty,
    sale_amount,
    unvalued_sale_amount,
    payment_received,
    payment_paid,
    receivable_outstanding,
    payable_outstanding,
    (sale_amount - purchase_amount)::decimal(14, 2) as gross_profit,
    case
        when sale_amount = 0 then null
        else ((sale_amount - purchase_amount) / sale_amount * 100)::decimal(8, 2)
    end as gross_margin_pct,
    {{ calendar_columns('report_date') }}
from with_balances
