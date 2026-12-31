INSERT INTO referrals VALUES (?,?,?,?,?,?,?,?,?)
ON CONFLICT(referral_id) DO UPDATE SET
 patient_id=excluded.patient_id, clinic_id=excluded.clinic_id, specialty=excluded.specialty,
 diagnosis_code=excluded.diagnosis_code, created_date=excluded.created_date,
 status=excluded.status, documents_complete=excluded.documents_complete,
 updated_at_utc=excluded.updated_at_utc
WHERE excluded.updated_at_utc > referrals.updated_at_utc
