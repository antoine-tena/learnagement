-- Laissez-passer à usage unique (30 s) vers un projet du lab ou de app/projects/.
-- Seule l'empreinte SHA-256 du jeton est gardée ; instants en UTC.
CREATE TABLE IF NOT EXISTS `LNM_project_pass` (
    `id_project_pass` INT AUTO_INCREMENT PRIMARY KEY,
    `token_digest` CHAR(64) NOT NULL,
    `project_name` VARCHAR(64) NOT NULL,
    `login` VARCHAR(100) NOT NULL,
    `expires_at` DATETIME NOT NULL,
    `used_at` DATETIME DEFAULT NULL,

    UNIQUE KEY `uq_project_pass_digest` (`token_digest`),
    KEY `idx_project_pass_project_login` (`project_name`, `login`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
