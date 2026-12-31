CREATE TABLE IF NOT EXISTS clinics (clinic_id TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS referrals (
 referral_id TEXT PRIMARY KEY, patient_id TEXT, clinic_id TEXT NOT NULL REFERENCES clinics,
 specialty TEXT NOT NULL, diagnosis_code TEXT, created_date TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('Pending','Scheduled','Completed','Cancelled')),
 documents_complete TEXT NOT NULL CHECK(documents_complete IN ('yes','no')),
 updated_at_utc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS source_history (
 referral_id TEXT REFERENCES referrals, updated_at_utc TEXT, snapshot TEXT NOT NULL,
 PRIMARY KEY (referral_id, updated_at_utc)
);
CREATE TABLE IF NOT EXISTS actions (
 action_id TEXT PRIMARY KEY, referral_id TEXT NOT NULL REFERENCES referrals,
 actor TEXT NOT NULL, note TEXT NOT NULL, next_contact TEXT NOT NULL, logged_utc TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS case_actions ON actions(referral_id,logged_utc);
CREATE VIEW IF NOT EXISTS worklist AS
WITH ranked AS (
 SELECT *, ROW_NUMBER() OVER (PARTITION BY referral_id ORDER BY logged_utc DESC,action_id DESC) AS rn
 FROM actions
), grouped AS (
 SELECT *, COUNT(*) OVER (PARTITION BY patient_id,clinic_id,specialty,created_date) AS same_day
 FROM referrals
)
SELECT g.referral_id,patient_id,clinic_id,specialty,diagnosis_code,created_date,status,
 documents_complete,updated_at_utc,actor,note,next_contact,
 CASE WHEN patient_id IS NOT NULL AND same_day>1 THEN 1 ELSE 0 END AS possible_duplicate
FROM grouped g LEFT JOIN ranked a ON a.referral_id=g.referral_id AND a.rn=1;
