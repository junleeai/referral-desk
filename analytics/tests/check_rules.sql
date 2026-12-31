select referral_id
from {{ ref('fact_referrals') }} f join {{ source('desk','referrals') }} s using(referral_id)
where f.created_date > (source_time at time zone 'UTC')::date
   or age_days < 0 or f.age_days <> check_date-s.created_date::date
   or pending+scheduled+completed+cancelled <> 1
   or f.status <> s.status or f.specialty <> s.specialty or f.clinic_id <> s.clinic_id
   or (due_date is not null) <> (s.status='Pending')
   or overdue+today <> coalesce((due_date<=check_date)::int,0)
   or flagged <> (s.patient_id is null or s.diagnosis_code is null or s.documents_complete='no' or duplicates=1)::int
