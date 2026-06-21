select
    summary_id,
    quality_score,
    check_score
from {{ ref('validation_summary') }}
where (quality_score is not null and (quality_score < 0 or quality_score > 100))
   or check_score < 0
   or check_score > 100
