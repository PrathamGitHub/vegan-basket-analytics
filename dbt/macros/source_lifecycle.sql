{% macro source_lifecycle(sheet_tab) %}
    select
        source_row_id,
        is_present,
        last_seen_at,
        load_id as last_seen_load_id,
        case when is_present then null else last_seen_at end as deleted_at,
        case when is_present then null else 'source_removed' end as deletion_reason
    from (
        select
            source_row_id,
            is_present,
            last_seen_at,
            load_id,
            row_number() over (
                partition by source_row_id
                order by last_seen_at desc, load_id desc
            ) as row_num
        from {{ source('etl', 'etl_source_snapshot') }}
        where sheet_tab = '{{ sheet_tab }}'
    ) ranked
    where row_num = 1
{% endmacro %}
