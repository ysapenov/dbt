-- Store-level weekly KPIs with window functions:
-- week-over-week growth, 4-week rolling average, and weekly rank across stores.
with weekly as (
    select
        week_start_date,
        store_id,
        sum(ftt_net_sales_value)  as net_sales,
        sum(ftt_net_sales_profit) as net_profit,
        sum(ftt_return_value)     as returns_value,
        sum(ftt_gross_sales_value) as gross_sales
    from {{ ref('fct_sales_weekly') }}
    group by all
)
select
    w.week_start_date,
    w.store_id,
    st.store_name,
    st.channel,
    w.net_sales,
    w.net_profit,
    round(w.net_profit / nullif(w.net_sales, 0), 4)                               as net_margin_pct,
    round(w.returns_value / nullif(w.gross_sales, 0), 4)                          as return_rate,
    lag(w.net_sales) over (partition by w.store_id order by w.week_start_date)     as net_sales_prev_week,
    round(
        w.net_sales / nullif(lag(w.net_sales) over (partition by w.store_id order by w.week_start_date), 0) - 1,
        4
    )                                                                               as net_sales_wow_growth,
    round(avg(w.net_sales) over (
        partition by w.store_id order by w.week_start_date
        rows between 3 preceding and current row
    ), 2)                                                                           as net_sales_4wk_avg,
    rank() over (partition by w.week_start_date order by w.net_sales desc)          as net_sales_rank_in_week
from weekly as w
inner join {{ ref('dim_store') }} as st on w.store_id = st.store_id
