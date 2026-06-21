{% macro resolve_transaction_date(timestamp_column, transaction_date_raw_column) %}
    case
        when {{ transaction_date_raw_column }} is not null
            and {{ transaction_date_raw_column }} != (
                (current_timestamp at time zone '{{ var("timezone") }}')::date
            )
        then {{ transaction_date_raw_column }}
        else ({{ timestamp_column }} at time zone 'UTC' at time zone '{{ var("timezone") }}')::date
    end
{% endmacro %}
