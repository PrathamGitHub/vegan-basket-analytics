{% macro calendar_columns(date_column) %}
    extract(year from {{ date_column }})::integer as calendar_year,
    extract(month from {{ date_column }})::integer as calendar_month,
    extract(day from {{ date_column }})::integer as calendar_day,
    dayname({{ date_column }}) as day_of_week,
    (dayofweek({{ date_column }}) in (0, 6)) as is_weekend,
    case
        when extract(month from {{ date_column }}) >= 4
            then extract(year from {{ date_column }})::integer
        else extract(year from {{ date_column }})::integer - 1
    end as fiscal_year,
    case
        when extract(month from {{ date_column }}) >= 4
            then extract(month from {{ date_column }})::integer - 3
        else extract(month from {{ date_column }})::integer + 9
    end as fiscal_month
{% endmacro %}
