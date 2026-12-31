select r.run_id,r.state,r.started_utc::timestamptz as started_time,r.retries,count(e.position_id) as deliveries,
       {% for key in ['inserted','updated','unchanged','stale','rejected'] %}
       count(*) filter(where e.outcome='{{ key }}') as {{ key }}{{ ',' if not loop.last }}
       {% endfor %}
from {{ source('desk','ehr_runs') }} r left join {{ ref('fact_synchronization_events') }} e using(run_id)
group by r.run_id,r.state,r.started_utc,r.retries
