-- Reconciliation: for every week and store, gross sales must equal net sales plus returns.
select week_start_date, store_id
from {{ ref('fct_sales_weekly') }}
group by all
having abs(sum(ftt_gross_sales_value) - sum(ftt_net_sales_value) - sum(ftt_return_value)) > 0.01
