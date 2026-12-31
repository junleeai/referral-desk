select referral_id, clinic_id, specialty, status, created_date, check_date, source_time,
       due_date, age_days, case when age_days < 7 then '0–6'
                               when age_days < 14 then '7–13'
                               when age_days < 30 then '14–29' else '30+' end as age_band,
       missing_id, missing_code, documents, duplicates, flagged, overdue, today,
       (status='Pending')::int as pending, (status='Scheduled')::int as scheduled,
       (status='Completed')::int as completed, (status='Cancelled')::int as cancelled
from {{ ref('int_queue') }}
