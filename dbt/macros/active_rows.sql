{% macro active_rows(relation) %}
    select *
    from {{ relation }}
    where coalesce(is_deleted, false) = false
{% endmacro %}
