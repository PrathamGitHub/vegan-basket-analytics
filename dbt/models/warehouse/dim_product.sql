select
    md5(product_code) as product_key,
    product_code,
    product_name,
    unit
from {{ ref('product_catalog') }}
