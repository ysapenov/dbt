select
    order_item_id,
    order_id,
    product_id,
    quantity,
    cast(unit_price as decimal(12, 2)) as unit_price
from {{ ref('raw_order_items') }}
