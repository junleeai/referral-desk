select r.*, c.clinic, d.week_start, d.month_start, coalesce(a.contacts,0) as contacts
from {{ ref('fact_referrals') }} r
join {{ ref('dim_clinic') }} c using(clinic_id)
join {{ ref('dim_date') }} d using(created_date)
left join (select referral_id,count(*) as contacts from {{ ref('fact_followups') }} group by referral_id) a using(referral_id)
