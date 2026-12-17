-- Timestamps are stored as UTC ISO 8601 text: 2026-12-17T09:00:00.000000Z.
-- The API will normalize timestamps before writing them.
CREATE TABLE IF NOT EXISTS symptom_logs (
    id INTEGER PRIMARY KEY,
    patient_id TEXT NOT NULL CHECK(length(trim(patient_id)) BETWEEN 1 AND 64),
    description TEXT NOT NULL CHECK(length(trim(description)) BETWEEN 1 AND 1000),
    severity INTEGER NOT NULL CHECK(typeof(severity) = 'integer' AND severity BETWEEN 1 AND 10),
    timestamp TEXT NOT NULL CHECK(length(timestamp) > 0)
);

-- Supports patient filtering and chronological ordering, including ties.
CREATE INDEX IF NOT EXISTS idx_patient_timestamp
    ON symptom_logs(patient_id, timestamp, id);
