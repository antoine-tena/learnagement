-- Table commune des comptes : porte l'unicité du login et du mail entre les trois tables
-- de personnes (`LNM_etudiant`, `LNM_enseignant`, `LNM_administratif`).
-- Remplace les triggers de V0.4.3 par des contraintes UNIQUE portables.

CREATE TABLE IF NOT EXISTS `LNM_account` (
    `id` INT NOT NULL AUTO_INCREMENT,
    `login` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
    `mail` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci DEFAULT NULL,
    `person_kind` ENUM('etudiant', 'enseignant', 'administratif') NOT NULL,
    PRIMARY KEY (`id`),
    UNIQUE KEY `uq_account_login` (`login`),
    UNIQUE KEY `uq_account_mail` (`mail`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

ALTER TABLE `LNM_administratif`
    ADD COLUMN `id_account` INT NULL DEFAULT NULL,
    ADD UNIQUE KEY `uq_administratif_account` (`id_account`),
    ADD CONSTRAINT `fk_administratif_account` FOREIGN KEY (`id_account`)
        REFERENCES `LNM_account` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT;

ALTER TABLE `LNM_enseignant`
    ADD COLUMN `id_account` INT NULL DEFAULT NULL,
    ADD UNIQUE KEY `uq_enseignant_account` (`id_account`),
    ADD CONSTRAINT `fk_enseignant_account` FOREIGN KEY (`id_account`)
        REFERENCES `LNM_account` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT;

ALTER TABLE `LNM_etudiant`
    ADD COLUMN `id_account` INT NULL DEFAULT NULL,
    ADD UNIQUE KEY `uq_etudiant_account` (`id_account`),
    ADD CONSTRAINT `fk_etudiant_account` FOREIGN KEY (`id_account`)
        REFERENCES `LNM_account` (`id`) ON DELETE RESTRICT ON UPDATE RESTRICT;

DROP TRIGGER IF EXISTS `administratif_in_one_table_insert`;
DROP TRIGGER IF EXISTS `administratif_in_one_table_update`;
DROP TRIGGER IF EXISTS `enseignant_in_one_table_insert`;
DROP TRIGGER IF EXISTS `enseignant_in_one_table_update`;
DROP TRIGGER IF EXISTS `etudiant_in_one_table_insert`;
DROP TRIGGER IF EXISTS `etudiant_in_one_table_update`;
DROP PROCEDURE IF EXISTS `assert_person_in_one_table`;

DELIMITER ;;

CREATE TRIGGER `administratif_delete_account` AFTER DELETE ON `LNM_administratif`
FOR EACH ROW
BEGIN
    IF OLD.`id_account` IS NOT NULL THEN
        DELETE FROM `LNM_account` WHERE `id` = OLD.`id_account`;
    END IF;
END;;

CREATE TRIGGER `enseignant_delete_account` AFTER DELETE ON `LNM_enseignant`
FOR EACH ROW
BEGIN
    IF OLD.`id_account` IS NOT NULL THEN
        DELETE FROM `LNM_account` WHERE `id` = OLD.`id_account`;
    END IF;
END;;

CREATE TRIGGER `etudiant_delete_account` AFTER DELETE ON `LNM_etudiant`
FOR EACH ROW
BEGIN
    IF OLD.`id_account` IS NOT NULL THEN
        DELETE FROM `LNM_account` WHERE `id` = OLD.`id_account`;
    END IF;
END;;

DELIMITER ;
