select
    events.business_event_id as payment_id,
    events.source_row_id,
    events.business_event_type as payment_type,
    events.transaction_date,
    case
        when events.business_event_type in ('vendor_payment', 'vendor_payment_refund')
            then vendors.vendor_key
    end as vendor_key,
    case
        when events.business_event_type in ('vendor_payment', 'vendor_payment_refund')
            then events.vendor_name
    end as vendor_name,
    case
        when events.business_event_type in ('customer_collection', 'customer_collection_refund')
            then customers.customer_key
    end as customer_key,
    case
        when events.business_event_type in ('customer_collection', 'customer_collection_refund')
            then events.customer_name
    end as customer_name,
    events.amount_rs,
    modes.payment_mode_key,
    events.payment_mode as payment_mode_name,
    events.source_timestamp,
    events.remarks,
    current_timestamp as ingested_at
from {{ ref('int_business_events') }} as events
left join {{ ref('dim_vendor') }} as vendors
    on events.business_event_type in ('vendor_payment', 'vendor_payment_refund')
    and lower(trim(events.vendor_name)) = vendors.vendor_name_normalized
left join {{ ref('dim_customer') }} as customers
    on events.business_event_type in ('customer_collection', 'customer_collection_refund')
    and lower(trim(events.customer_name)) = customers.customer_name_normalized
left join {{ ref('dim_payment_mode') }} as modes
    on lower(events.payment_mode) = modes.payment_mode_key
