with daily_product_activity as (
    select
        transaction_date as report_date,
        product_code,
        product_name,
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
    group by transaction_date, product_code, product_name
),

spine as (
    select date_key as report_date
    from {{ ref('dim_date') }}
),

products as (
    select
        product_code,
        product_name
    from {{ ref('dim_product') }}
),

grid as (
    select
        spine.report_date,
        products.product_code,
        products.product_name
    from spine
    cross join products
),

filled as (
    select
        grid.report_date,
        grid.product_code,
        grid.product_name,
        coalesce(daily_product_activity.purchase_qty, 0) as purchase_qty,
        coalesce(daily_product_activity.purchase_amount, 0) as purchase_amount,
        coalesce(daily_product_activity.sale_qty, 0) as sale_qty,
        coalesce(daily_product_activity.sale_amount, 0) as sale_amount,
        coalesce(daily_product_activity.unvalued_sale_amount, 0) as unvalued_sale_amount
    from grid
    left join daily_product_activity
        on grid.report_date = daily_product_activity.report_date
        and grid.product_code = daily_product_activity.product_code
),

with_inventory as (
    select
        filled.*,
        sum(filled.purchase_qty - filled.sale_qty) over (
            partition by filled.product_code
            order by filled.report_date
            rows between unbounded preceding and current row
        )::decimal(12, 3) as inventory_on_hand_qty,
        rates.latest_purchase_rate_rs
    from filled
    left join {{ ref('int_latest_purchase_rates') }} as rates
        on filled.product_code = rates.product_code
),

final as (
    select
        report_date,
        product_code,
        product_name,
        purchase_qty,
        purchase_amount,
        sale_qty,
        sale_amount,
        unvalued_sale_amount,
        (sale_amount - purchase_amount)::decimal(14, 2) as gross_profit,
        case
            when sale_amount = 0 then null
            else ((sale_amount - purchase_amount) / sale_amount * 100)::decimal(8, 2)
        end as gross_margin_pct,
        inventory_on_hand_qty,
        (inventory_on_hand_qty * coalesce(latest_purchase_rate_rs, 0))::decimal(14, 2)
            as inventory_on_hand_value,
        {{ calendar_columns('report_date') }}
    from with_inventory
)

select * from final
