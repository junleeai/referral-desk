select referral_id, clinic_id, specialty, status, created_date::date as created_date,
       updated_at_utc::timestamptz as source_time, next_contact::date as next_contact,
       (patient_id is null)::int as missing_id,
       (diagnosis_code is null)::int as missing_code,
       (documents_complete = 'no')::int as documents, possible_duplicate as duplicates
from {{ source('desk','worklist') }}
