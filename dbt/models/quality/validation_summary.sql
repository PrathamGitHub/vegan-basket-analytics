with active_transactions as (
    select source_row_id
    from {{ ref('stg_transaction_log') }}
    where coalesce(is_deleted, false) = false
),

total_rows as (
    select count(*) as total_active_rows
    from active_transactions
),

check_catalog as (
    select *
    from (
        values
            ('quality_unknown_vendor', 'Unknown vendor'),
            ('quality_unknown_customer', 'Unknown customer'),
            ('quality_missing_rate', 'Missing rate'),
            ('quality_future_transaction_date', 'Future transaction date'),
            ('quality_invalid_transaction_type', 'Invalid transaction type'),
            ('quality_invalid_payment_mode', 'Invalid payment mode'),
            ('quality_negative_quantity', 'Negative quantity'),
            ('quality_negative_payment', 'Negative payment'),
            ('quality_suspicious_business_event', 'Suspicious business event combination')
    ) as checks (check_id, check_name)
),

check_metrics as (
    select
        catalog.check_id,
        catalog.check_name,
        coalesce(count(distinct details.source_row_id), 0) as violation_row_count,
        coalesce(count(*), 0) as violation_count
    from check_catalog as catalog
    left join {{ ref('validation_details') }} as details
        on catalog.check_id = details.check_id
    group by catalog.check_id, catalog.check_name
),

per_check_summary as (
    select
        metrics.check_id,
        metrics.check_name,
        'warning' as severity,
        total_rows.total_active_rows,
        metrics.violation_count,
        metrics.violation_row_count,
        case
            when total_rows.total_active_rows = 0 then 100.0
            else round(
                (
                    1.0
                    - (metrics.violation_row_count::double / total_rows.total_active_rows)
                ) * 100.0,
                2
            )
        end as pass_rate_pct,
        case
            when total_rows.total_active_rows = 0 then 100.0
            else round(
                (
                    1.0
                    - (metrics.violation_row_count::double / total_rows.total_active_rows)
                ) * 100.0,
                2
            )
        end as check_score,
        null::double as quality_score,
        null::double as row_pass_rate_pct,
        null::double as warning_rate_pct,
        current_timestamp as validated_at
    from check_metrics as metrics
    cross join total_rows
),

rows_with_warnings as (
    select count(distinct source_row_id) as affected_row_count
    from {{ ref('validation_details') }}
),

overall_summary as (
    select
        'overall' as check_id,
        'Overall data quality' as check_name,
        'warning' as severity,
        total_rows.total_active_rows,
        (select count(*) from {{ ref('validation_details') }}) as violation_count,
        rows_with_warnings.affected_row_count as violation_row_count,
        null::double as pass_rate_pct,
        round(avg(per_check_summary.check_score), 2) as check_score,
        round(avg(per_check_summary.check_score), 2) as quality_score,
        case
            when total_rows.total_active_rows = 0 then 100.0
            else round(
                (
                    1.0
                    - (
                        rows_with_warnings.affected_row_count::double
                        / total_rows.total_active_rows
                    )
                ) * 100.0,
                2
            )
        end as row_pass_rate_pct,
        case
            when total_rows.total_active_rows = 0 then 0.0
            else round(
                (
                    rows_with_warnings.affected_row_count::double
                    / total_rows.total_active_rows
                ) * 100.0,
                2
            )
        end as warning_rate_pct,
        current_timestamp as validated_at
    from per_check_summary
    cross join total_rows
    cross join rows_with_warnings
    group by
        total_rows.total_active_rows,
        rows_with_warnings.affected_row_count
)

select
    check_id as summary_id,
    check_id,
    check_name,
    severity,
    total_active_rows,
    violation_count,
    violation_row_count,
    pass_rate_pct,
    check_score,
    quality_score,
    row_pass_rate_pct,
    warning_rate_pct,
    validated_at
from per_check_summary

union all

select
    check_id as summary_id,
    check_id,
    check_name,
    severity,
    total_active_rows,
    violation_count,
    violation_row_count,
    pass_rate_pct,
    check_score,
    quality_score,
    row_pass_rate_pct,
    warning_rate_pct,
    validated_at
from overall_summary
