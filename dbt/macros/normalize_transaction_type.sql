{% macro normalize_transaction_type(column_name) %}
    case
        when {{ column_name }} is null then null
        when lower(trim({{ column_name }})) like 'purchase%' then 'Purchase'
        when lower(trim({{ column_name }})) like 'sale%' then 'Sale'
        else trim({{ column_name }})
    end
{% endmacro %}
