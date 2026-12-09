-- mart_store_weekly_performance must have exactly one row per store and week.
select week_start_date, store_id, count(*) as n
from {{ ref('mart_store_weekly_performance') }}
group by all
having count(*) > 1
