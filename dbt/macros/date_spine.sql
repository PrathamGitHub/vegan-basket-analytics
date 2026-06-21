{% macro date_spine(min_date, max_date) %}
    select cast(day_value as date) as report_date
    from (
        select unnest(
            generate_series(
                cast({{ min_date }} as date),
                cast({{ max_date }} as date),
                interval 1 day
            )
        ) as day_value
    ) as spine
{% endmacro %}
