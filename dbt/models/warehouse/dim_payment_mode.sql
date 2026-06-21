select
    payment_mode_key,
    payment_mode_name
from {{ ref('payment_mode_catalog') }}
