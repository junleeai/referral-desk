select action_id, referral_id, logged_utc::timestamptz as action_time,
       next_contact::date as next_contact, coalesce(outcome,'Unspecified') as outcome
from {{ source('desk','actions') }} left join {{ source('desk','contact_details') }} using(action_id)
