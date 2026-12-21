-- L'emploi du temps d'ADE dans la base (learnagement#T-110) : `EXT_seance_planned` garde une ligne
-- par séance iCal, reconnue par son UID. Horodatages en UTC.
-- Aucun code n'écrivait la table : une ligne ajoutée à la main arrête la migration avant tout
-- changement (docs/prod.md).

DELIMITER ;;

DROP PROCEDURE IF EXISTS `check_planned_sessions_empty`;;

CREATE PROCEDURE `check_planned_sessions_empty`()
BEGIN
    IF EXISTS (SELECT 1 FROM `EXT_seance_planned`) THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'EXT_seance_planned non vide : a sauvegarder puis vider (docs/prod.md)';
    END IF;
END;;

DELIMITER ;

CALL `check_planned_sessions_empty`();
DROP PROCEDURE `check_planned_sessions_empty`;

ALTER TABLE `EXT_seance_planned`
    DROP INDEX `SECONDARY`,
    DROP COLUMN `duree_h`,
    DROP COLUMN `id_enseignant`,
    MODIFY `id_seance_type` INT NULL DEFAULT NULL,
    MODIFY `id_module` INT NULL DEFAULT NULL,
    ADD COLUMN `end_date` DATETIME NOT NULL,
    ADD COLUMN `ical_uid` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_bin NOT NULL,
    ADD COLUMN `summary` VARCHAR(255) NOT NULL,
    ADD COLUMN `snapshot_at` DATETIME NOT NULL COMMENT 'Instantané qui a donné cet état',
    ADD COLUMN `cancelled_at` DATETIME NULL DEFAULT NULL,
    ADD UNIQUE KEY `SECONDARY` (`ical_uid`);

-- Une séance est dans l'agenda d'une filière, ou de plusieurs (cours commun).
CREATE TABLE `EXT_seance_planned_as_calendar` (
    `id_seance_planned` INT NOT NULL,
    `calendar` VARCHAR(50) NOT NULL,
    PRIMARY KEY (`id_seance_planned`, `calendar`),
    CONSTRAINT `FK_planned_calendar_as_session` FOREIGN KEY (`id_seance_planned`)
        REFERENCES `EXT_seance_planned` (`id_seance_planned`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `EXT_seance_planned_as_groupe` (
    `id_seance_planned` INT NOT NULL,
    `id_groupe` INT NOT NULL,
    PRIMARY KEY (`id_seance_planned`, `id_groupe`),
    CONSTRAINT `FK_planned_groupe_as_session` FOREIGN KEY (`id_seance_planned`)
        REFERENCES `EXT_seance_planned` (`id_seance_planned`) ON DELETE CASCADE,
    CONSTRAINT `FK_planned_groupe_as_groupe` FOREIGN KEY (`id_groupe`)
        REFERENCES `LNM_groupe` (`id_groupe`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `EXT_seance_planned_as_enseignant` (
    `id_seance_planned` INT NOT NULL,
    `id_enseignant` INT NOT NULL,
    PRIMARY KEY (`id_seance_planned`, `id_enseignant`),
    CONSTRAINT `FK_planned_enseignant_as_session` FOREIGN KEY (`id_seance_planned`)
        REFERENCES `EXT_seance_planned` (`id_seance_planned`) ON DELETE CASCADE,
    CONSTRAINT `FK_planned_enseignant_as_enseignant` FOREIGN KEY (`id_enseignant`)
        REFERENCES `LNM_enseignant` (`id_enseignant`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Effacement demandé par un enseignant : la séance ne lui est plus reliée. Des identifiants
-- seulement, le nom reste sur sa fiche.
CREATE TABLE `EXT_seance_planned_erased_enseignant` (
    `id_seance_planned` INT NOT NULL,
    `id_enseignant` INT NOT NULL,
    PRIMARY KEY (`id_seance_planned`, `id_enseignant`),
    CONSTRAINT `FK_planned_erased_as_session` FOREIGN KEY (`id_seance_planned`)
        REFERENCES `EXT_seance_planned` (`id_seance_planned`) ON DELETE CASCADE,
    CONSTRAINT `FK_planned_erased_as_enseignant` FOREIGN KEY (`id_enseignant`)
        REFERENCES `LNM_enseignant` (`id_enseignant`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Les anciens horaires d'une séance déplacée.
CREATE TABLE `EXT_seance_planned_move` (
    `id_seance_planned_move` INT NOT NULL AUTO_INCREMENT,
    `id_seance_planned` INT NOT NULL,
    `previous_date` DATETIME NOT NULL,
    `previous_end_date` DATETIME NOT NULL,
    `moved_at` DATETIME NOT NULL,
    PRIMARY KEY (`id_seance_planned_move`),
    CONSTRAINT `FK_planned_move_as_session` FOREIGN KEY (`id_seance_planned`)
        REFERENCES `EXT_seance_planned` (`id_seance_planned`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Ce qui n'a pas été reconnu : le texte d'origine (vidé 30 jours après la séance) et la raison.
CREATE TABLE `EXT_seance_planned_unrecognized` (
    `id_seance_planned` INT NOT NULL,
    `line_number` SMALLINT NOT NULL,
    `element` VARCHAR(20) NOT NULL,
    `raw_text` VARCHAR(255) NOT NULL,
    `reason` VARCHAR(40) NOT NULL,
    PRIMARY KEY (`id_seance_planned`, `line_number`),
    CONSTRAINT `FK_planned_unrecognized_as_session` FOREIGN KEY (`id_seance_planned`)
        REFERENCES `EXT_seance_planned` (`id_seance_planned`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- Dernier instantané appliqué par agenda : un plus ancien est refusé.
CREATE TABLE `EXT_calendar_import` (
    `calendar` VARCHAR(50) NOT NULL,
    `snapshot_at` DATETIME NOT NULL,
    PRIMARY KEY (`calendar`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
