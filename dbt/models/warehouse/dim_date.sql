with bounds as (
    select
        min(transaction_date) as min_date,
        greatest(
            max(transaction_date),
            current_date
        ) + interval 1 year as max_date
    from (
        select transaction_date from {{ ref('int_transaction_items') }}
        union all
        select transaction_date from {{ ref('int_business_events') }}
    ) as activity_dates
),

spine as (
    {{ date_spine('(select min_date from bounds)', '(select max_date from bounds)') }}
)

select
    spine.report_date as date_key,
    {{ calendar_columns('spine.report_date') }}
from spine
