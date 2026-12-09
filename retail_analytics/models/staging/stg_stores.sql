select
    store_id,
    store_name,
    city,
    state,
    channel,
    cast(opened_on as date) as opened_on
from {{ ref('raw_stores') }}
