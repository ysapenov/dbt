-- Line-grain sales fact. Measures (ftt_ prefix) are documented in _marts.yml;
-- fct_sales_weekly picks them up automatically through get_measure_columns().
select
    order_item_id,
    order_id,
    order_date,
    store_id,
    customer_id,
    product_id,
    order_status,

    case when order_status in ('completed', 'returned') then line_value    else 0 end as ftt_gross_sales_value,
    case when order_status in ('completed', 'returned') then quantity      else 0 end as ftt_gross_sales_units,
    case when order_status in ('completed', 'returned') then line_cost     else 0 end as ftt_gross_sales_cost,
    case when order_status = 'returned'                 then line_value    else 0 end as ftt_return_value,
    case when order_status = 'returned'                 then quantity      else 0 end as ftt_return_units,
    case when order_status = 'completed'                then line_value    else 0 end as ftt_net_sales_value,
    case when order_status = 'completed'                then quantity      else 0 end as ftt_net_sales_units,
    case when order_status = 'completed'                then line_value - line_cost else 0 end as ftt_net_sales_profit,
    case when order_status = 'completed'                then line_discount else 0 end as ftt_promo_value,
    case when order_status = 'cancelled'                then line_value    else 0 end as ftt_cancelled_value
from {{ ref('int_order_lines') }}
