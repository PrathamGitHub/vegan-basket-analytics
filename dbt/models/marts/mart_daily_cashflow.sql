with spine as (
    select date_key as report_date
    from {{ ref('dim_date') }}
),

filled as (
    select
        spine.report_date,
        coalesce(payments.payment_received, 0) as payment_received,
        coalesce(payments.payment_paid, 0) as payment_paid,
        coalesce(payments.cash_received, 0) as cash_received,
        coalesce(payments.online_received, 0) as online_received,
        coalesce(payments.cash_paid, 0) as cash_paid,
        coalesce(payments.online_paid, 0) as online_paid
    from spine
    left join {{ ref('int_daily_payment_activity') }} as payments
        on spine.report_date = payments.report_date
)

select
    report_date,
    payment_received,
    payment_paid,
    (payment_received - payment_paid)::decimal(14, 2) as net_cashflow,
    cash_received,
    online_received,
    cash_paid,
    online_paid,
    {{ calendar_columns('report_date') }}
from filled
