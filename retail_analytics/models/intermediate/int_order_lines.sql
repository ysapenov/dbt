-- Order lines enriched with order status and cost, with sales split into
-- gross / return / net buckets so marts can just sum them.
with orders as (
    select * from {{ ref('stg_orders') }}
),
items as (
    select * from {{ ref('stg_order_items') }}
),
products as (
    select * from {{ ref('stg_products') }}
)
select
    items.order_item_id,
    items.order_id,
    orders.order_date,
    orders.store_id,
    orders.customer_id,
    items.product_id,
    orders.order_status,
    items.quantity,
    items.unit_price,
    products.unit_cost,
    products.list_price,
    items.quantity * items.unit_price                                as line_value,
    items.quantity * products.unit_cost                              as line_cost,
    items.quantity * (products.list_price - items.unit_price)        as line_discount
from items
inner join orders   on items.order_id = orders.order_id
inner join products on items.product_id = products.product_id
