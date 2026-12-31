CREATE TABLE IF NOT EXISTS ehr_checkpoint (
    singleton INTEGER PRIMARY KEY CHECK (singleton = 1),
    position_id BIGINT NOT NULL, digest TEXT NOT NULL, saved_utc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ehr_runs (
    run_id TEXT PRIMARY KEY, started_utc TEXT NOT NULL, finished_utc TEXT,
    state TEXT NOT NULL, start_position BIGINT, end_position BIGINT,
    inserted INTEGER NOT NULL DEFAULT 0, updated INTEGER NOT NULL DEFAULT 0,
    unchanged INTEGER NOT NULL DEFAULT 0, stale INTEGER NOT NULL DEFAULT 0,
    rejected INTEGER NOT NULL DEFAULT 0, pages INTEGER NOT NULL DEFAULT 0,
    retries INTEGER NOT NULL DEFAULT 0, error TEXT
);
CREATE TABLE IF NOT EXISTS ehr_events (
    position_id BIGINT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES ehr_runs,
    referral_id TEXT, source_version TEXT, source_utc TEXT,
    received_utc TEXT NOT NULL, outcome TEXT NOT NULL,
    resource_hash TEXT NOT NULL, digest TEXT NOT NULL, reason TEXT, rejected_json TEXT
);
CREATE INDEX IF NOT EXISTS ehr_versions ON ehr_events(referral_id, source_version);
CREATE INDEX IF NOT EXISTS ehr_times ON ehr_events(referral_id, source_utc);
CREATE VIEW IF NOT EXISTS ehr_review AS
SELECT position_id, referral_id, source_version, reason, rejected_json, received_utc, run_id
FROM ehr_events WHERE outcome='rejected';
