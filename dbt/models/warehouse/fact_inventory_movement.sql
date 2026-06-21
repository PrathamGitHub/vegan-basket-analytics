select
    items.transaction_item_id as movement_id,
    items.source_row_id,
    items.business_event_type as movement_type,
    items.transaction_date,
    products.product_key,
    products.product_code,
    products.product_name,
    case
        when items.business_event_type = 'inventory_purchase'
            then vendors.vendor_key
    end as vendor_key,
    case
        when items.business_event_type = 'inventory_purchase'
            then items.vendor_name
    end as vendor_name,
    case
        when items.business_event_type = 'customer_sale'
            then customers.customer_key
    end as customer_key,
    case
        when items.business_event_type = 'customer_sale'
            then items.customer_name
    end as customer_name,
    items.quantity_kg,
    items.rate_rs,
    items.line_value_rs,
    items.rate_lookup_status,
    items.source_timestamp,
    items.remarks,
    current_timestamp as ingested_at
from {{ ref('int_transaction_items') }} as items
inner join {{ ref('dim_product') }} as products
    on items.product_code = products.product_code
left join {{ ref('dim_vendor') }} as vendors
    on items.business_event_type = 'inventory_purchase'
    and lower(trim(items.vendor_name)) = vendors.vendor_name_normalized
left join {{ ref('dim_customer') }} as customers
    on items.business_event_type = 'customer_sale'
    and lower(trim(items.customer_name)) = customers.customer_name_normalized
