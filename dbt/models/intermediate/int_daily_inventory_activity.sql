select
    transaction_date as report_date,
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
    )::decimal(14, 2) as purchase_amount,
    sum(
        case
            when movement_type = 'inventory_purchase'
                and rate_lookup_status != 'matched'
                then coalesce(line_value_rs, 0)
            else 0
        end
    )::decimal(14, 2) as unvalued_purchase_amount,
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
    )::decimal(14, 2) as sale_amount,
    sum(
        case
            when movement_type = 'customer_sale'
                and rate_lookup_status != 'matched'
                then coalesce(line_value_rs, 0)
            else 0
        end
    )::decimal(14, 2) as unvalued_sale_amount
from {{ ref('fact_inventory_movement') }}
group by transaction_date
