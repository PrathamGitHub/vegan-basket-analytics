with active_transactions as (
    select *
    from {{ ref('stg_transaction_log') }}
    where coalesce(is_deleted, false) = false
      and payment_rs != 0
),

classified as (
    select
        source_row_id,
        source_row_number,
        timestamp as source_timestamp,
        resolved_transaction_date as transaction_date,
        transaction_type,
        vendor_name,
        customer_name,
        payment_rs as amount_rs,
        payment_mode,
        remarks,
        case
            when transaction_type = 'Purchase' and payment_rs > 0 then 'vendor_payment'
            when transaction_type = 'Purchase' and payment_rs < 0 then 'vendor_payment_refund'
            when transaction_type = 'Sale' and payment_rs > 0 then 'customer_collection'
            when transaction_type = 'Sale' and payment_rs < 0 then 'customer_collection_refund'
        end as business_event_type
    from active_transactions
)

select
    md5(source_row_id || ':payment') as business_event_id,
    source_row_id,
    source_row_number,
    source_timestamp,
    transaction_date,
    transaction_type,
    business_event_type,
    vendor_name,
    customer_name,
    amount_rs,
    payment_mode,
    remarks
from classified
