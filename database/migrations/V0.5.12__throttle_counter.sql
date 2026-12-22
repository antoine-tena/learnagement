-- Compteurs des limites de l'API (learnagement#T-101), partagés par tous ses processus.
-- `counter_key` est une empreinte HMAC : ni login ni adresse en clair. Instants en secondes
-- depuis l'époque (UTC). Une ligne vit une heure au plus après son dernier échec, puis est purgée.

CREATE TABLE IF NOT EXISTS LNM_throttle_counter (
    counter_key VARCHAR(80) NOT NULL PRIMARY KEY,
    hits INT NOT NULL,
    locked_until DOUBLE NOT NULL DEFAULT 0,
    expires_at DOUBLE NOT NULL,
    INDEX idx_throttle_counter_expires_at (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
