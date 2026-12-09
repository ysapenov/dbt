-- Weekly aggregate by store and product option.
-- Measure list is generated from fct_sales's documented columns (see macros/get_measure_columns.sql),
-- so a new documented measure flows into this model with no SQL change.
{%- set measures = get_measure_columns('fct_sales') %}

select
    d.week_start_date,
    d.iso_year,
    d.iso_week,
    s.store_id,
    p.option_id,
    p.category
    {%- for m in measures %}
    , sum(s.{{ m }}) as {{ m }}
    {%- endfor %}
from {{ ref('fct_sales') }} as s
inner join {{ ref('dim_date') }}    as d on s.order_date = d.date_day
inner join {{ ref('dim_product') }} as p on s.product_id = p.product_id
group by all
