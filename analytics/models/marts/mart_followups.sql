select (action_time at time zone 'UTC')::date as action_date, outcome,
       count(*) as contacts, count(distinct referral_id) as contacted_referrals
from {{ ref('fact_followups') }}
group by 1,2
