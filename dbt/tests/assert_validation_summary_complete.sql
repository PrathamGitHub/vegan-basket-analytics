-- Expect nine per-check rows plus one overall summary row.
select 1 as failure
where (select count(*) from {{ ref('validation_summary') }}) != 10
