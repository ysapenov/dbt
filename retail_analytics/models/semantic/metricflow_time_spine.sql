-- Daily time spine for MetricFlow. It covers the same range as dim_date, so cumulative
-- and period-over-period metrics have a row for every day, including days with no sales.
{{ config(materialized='table') }}

select date_day
from {{ ref('dim_date') }}
