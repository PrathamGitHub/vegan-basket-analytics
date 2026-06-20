{#-
  Propagate staging soft-deletes to fact tables during incremental merges.
  Facts inherit is_deleted when their source_row_id is marked deleted in staging.
-#}
{% macro soft_delete_from_staging(fact_relation, staging_relation) %}
    update {{ fact_relation }} as facts
    set
        is_deleted = true,
        deleted_at = staging.deleted_at,
        deletion_reason = staging.deletion_reason
    from {{ staging_relation }} as staging
    where facts.source_row_id = staging.source_row_id
      and coalesce(staging.is_deleted, false) = true
      and coalesce(facts.is_deleted, false) = false
{% endmacro %}
