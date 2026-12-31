select position_id, run_id, referral_id as reported_id, source_version, source_utc,
       received_utc::timestamptz as received_time, outcome
from {{ source('desk','ehr_events') }}
