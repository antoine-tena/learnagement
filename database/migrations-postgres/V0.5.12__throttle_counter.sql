-- Portage PostgreSQL 17 de V0.5.12__throttle_counter.sql (learnagement#T-101).
-- `counter_key` est une empreinte HMAC ; instants en secondes depuis l'époque (UTC).

CREATE TABLE IF NOT EXISTS LNM_throttle_counter (
    counter_key VARCHAR(80) NOT NULL PRIMARY KEY,
    hits INTEGER NOT NULL,
    locked_until DOUBLE PRECISION NOT NULL DEFAULT 0,
    expires_at DOUBLE PRECISION NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_throttle_counter_expires_at ON LNM_throttle_counter (expires_at);
