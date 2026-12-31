CREATE INDEX IF NOT EXISTS duplicate_candidates
 ON referrals(patient_id,clinic_id,specialty,created_date,referral_id);
CREATE INDEX IF NOT EXISTS clinic_worklist
 ON referrals(clinic_id,status,specialty,created_date,referral_id);
CREATE INDEX IF NOT EXISTS referral_age ON referrals(created_date,referral_id);
CREATE INDEX IF NOT EXISTS contact_order ON actions(referral_id,logged_utc,action_id);
CREATE TABLE IF NOT EXISTS contact_details (
 action_id TEXT PRIMARY KEY REFERENCES actions,
 outcome TEXT NOT NULL, assigned_to TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS review_history (
 kind TEXT NOT NULL CHECK(kind IN ('referral','event')),
 item TEXT NOT NULL, source_stamp TEXT NOT NULL, duplicate_flag INTEGER NOT NULL,
 revision INTEGER NOT NULL, state TEXT NOT NULL CHECK(state IN ('Open','Under review','Resolved','Dismissed')),
 actor TEXT NOT NULL, note TEXT NOT NULL, logged_utc TEXT NOT NULL,
 PRIMARY KEY(kind,item,source_stamp,duplicate_flag,revision)
);
