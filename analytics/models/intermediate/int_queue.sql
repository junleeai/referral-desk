with dated as (
    select *, date '{{ var("check_date") }}' as check_date,
           case when status='Pending' then coalesce(next_contact,created_date+7) end as due_date
    from {{ ref('stg_referrals') }}
)
select *, check_date-created_date as age_days,
       (missing_id+missing_code+documents+duplicates > 0)::int as flagged,
       coalesce((due_date < check_date)::int,0) as overdue,
       coalesce((due_date = check_date)::int,0) as today
from dated
