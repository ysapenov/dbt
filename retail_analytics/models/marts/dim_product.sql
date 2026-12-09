select
    product_id,
    product_name,
    category,
    option_id,
    list_price,
    unit_cost,
    round(1 - unit_cost / list_price, 3) as list_margin_pct
from {{ ref('stg_products') }}
