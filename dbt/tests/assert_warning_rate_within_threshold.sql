{{ config(severity='warn') }}

-- KPI target: warning rate should stay at or below 25% (critical threshold).
select
    check_id,
    warning_rate_pct
from {{ ref('validation_summary') }}
where check_id = 'overall'
  and warning_rate_pct > 25
