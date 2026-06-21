select
    transaction_date as report_date,
    sum(
        case
            when payment_type in ('customer_collection', 'customer_collection_refund')
                then amount_rs
            else 0
        end
    )::decimal(14, 2) as payment_received,
    sum(
        case
            when payment_type in ('vendor_payment', 'vendor_payment_refund')
                then amount_rs
            else 0
        end
    )::decimal(14, 2) as payment_paid,
    sum(
        case
            when payment_type in ('customer_collection', 'customer_collection_refund')
                and payment_mode_key = 'cash'
                then amount_rs
            else 0
        end
    )::decimal(14, 2) as cash_received,
    sum(
        case
            when payment_type in ('customer_collection', 'customer_collection_refund')
                and payment_mode_key = 'online'
                then amount_rs
            else 0
        end
    )::decimal(14, 2) as online_received,
    sum(
        case
            when payment_type in ('vendor_payment', 'vendor_payment_refund')
                and payment_mode_key = 'cash'
                then amount_rs
            else 0
        end
    )::decimal(14, 2) as cash_paid,
    sum(
        case
            when payment_type in ('vendor_payment', 'vendor_payment_refund')
                and payment_mode_key = 'online'
                then amount_rs
            else 0
        end
    )::decimal(14, 2) as online_paid
from {{ ref('fact_payment') }}
group by transaction_date
