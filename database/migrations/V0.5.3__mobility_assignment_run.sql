-- Lancements de l'affectation de mobilité (learnagement#T-102).
-- Horodatages en UTC. `running_lock` vaut 1 pendant le calcul et NULL ensuite : son index unique
-- refuse un second lancement en cours, quel que soit le processus de l'API.

CREATE TABLE IF NOT EXISTS `MOB_assignment_run` (
    `id_assignment_run` INT NOT NULL AUTO_INCREMENT,
    `requested_by` INT NOT NULL COMMENT 'Numéro de la personne qui a lancé',
    `parameters` TEXT NOT NULL COMMENT 'Paramètres du lancement, en JSON',
    `state` VARCHAR(20) NOT NULL,
    `running_lock` TINYINT NULL DEFAULT NULL,
    `progress` TINYINT NOT NULL DEFAULT 0,
    `step` VARCHAR(120) NOT NULL,
    `eligible_count` INT NULL DEFAULT NULL,
    `assigned_count` INT NULL DEFAULT NULL,
    `error_code` VARCHAR(20) NULL DEFAULT NULL,
    `started_at` DATETIME NOT NULL,
    `heartbeat_at` DATETIME NOT NULL,
    `finished_at` DATETIME NULL DEFAULT NULL,
    PRIMARY KEY (`id_assignment_run`),
    UNIQUE KEY `UX_assignment_run_lock` (`running_lock`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
