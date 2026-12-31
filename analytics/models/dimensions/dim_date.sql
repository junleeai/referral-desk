with days as (
    select generate_series(min(created_date)::timestamp,max(check_date)::timestamp, interval '1 day')::date as created_date
    from {{ ref('int_queue') }}
)
select created_date, date_trunc('week',created_date)::date as week_start,
       date_trunc('month',created_date)::date as month_start
from days
