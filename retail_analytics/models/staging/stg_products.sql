select
    product_id,
    product_name,
    category,
    option_id,
    cast(list_price as decimal(12, 2)) as list_price,
    cast(unit_cost as decimal(12, 2))  as unit_cost
from {{ ref('raw_products') }}
