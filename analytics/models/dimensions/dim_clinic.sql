select clinic_id, replace(clinic_id,'_',' ') as clinic from {{ source('desk','clinics') }}
