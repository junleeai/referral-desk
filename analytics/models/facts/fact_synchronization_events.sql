select e.*, r.referral_id
from {{ ref('stg_events') }} e
left join {{ ref('fact_referrals') }} r on e.reported_id=r.referral_id and e.outcome <> 'rejected'
