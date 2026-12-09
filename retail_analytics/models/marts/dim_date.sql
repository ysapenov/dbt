-- Calendar dimension with ISO week and "this week / last week / same week last year" flags,
-- the same flags the production period-filter model in ../fact segmentation relies on.
with bounds as (
    select min(order_date) as min_date, max(order_date) as max_date
    from {{ ref('stg_orders') }}
),
days as (
    select cast(unnest(generate_series(min_date - interval 365 day, max_date, interval 1 day)) as date) as date_day
    from bounds
)
select
    date_day,
    extract(year from date_day)                            as calendar_year,
    extract(month from date_day)                           as calendar_month,
    strftime(date_day, '%Y-%m')                            as year_month,
    extract(isoyear from date_day)                         as iso_year,
    extract(week from date_day)                            as iso_week,
    cast(date_trunc('week', date_day) as date)             as week_start_date,
    dayname(date_day)                                      as day_name,
    extract(isodow from date_day) >= 6                     as is_weekend,
    date_trunc('week', date_day) = date_trunc('week', b.max_date)                          as is_current_week,
    date_trunc('week', date_day) = date_trunc('week', b.max_date - interval 7 day)         as is_last_week,
    date_trunc('week', date_day) = date_trunc('week', b.max_date - interval 364 day)       as is_ly_current_week,
    date_trunc('week', date_day) = date_trunc('week', b.max_date - interval 371 day)       as is_ly_last_week
from days
cross join bounds as b
