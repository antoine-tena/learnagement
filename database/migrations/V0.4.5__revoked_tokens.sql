-- Jetons JWT révoqués à la déconnexion (learnagement#T-68).
-- Purgés automatiquement à l'expiration (`expires_at`).

CREATE TABLE IF NOT EXISTS LNM_revoked_token (
    jti VARCHAR(64) NOT NULL PRIMARY KEY,
    expires_at DATETIME NOT NULL,
    INDEX idx_revoked_token_expires_at (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
