select run_id
from {{ ref('mart_sync') }} m join {{ source('desk','ehr_runs') }} s using(run_id)
where m.deliveries <> s.inserted+s.updated+s.unchanged+s.stale+s.rejected
{% for col in ['inserted','updated','unchanged','stale','rejected'] %}
   or m.{{ col }} <> s.{{ col }}
{% endfor %}
