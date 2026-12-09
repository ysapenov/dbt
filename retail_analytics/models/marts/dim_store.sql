select
    store_id,
    store_name,
    city,
    state,
    channel,
    opened_on
from {{ ref('stg_stores') }}
