-- Deux étudiants peuvent faire le même stage (learnagement#T-111) : la clé devient (étudiant,
-- date de début) et l'intitulé va jusqu'à 255 caractères. La carte des stages (learnagement#T-115)
-- situe les villes dans `LNM_city`.
-- Aucune donnée n'est effacée ni modifiée : deux stages d'un étudiant qui commencent le même jour
-- arrêtent la migration avant tout changement (docs/prod.md).

DELIMITER ;;

DROP PROCEDURE IF EXISTS `check_internship_start_dates`;;

CREATE PROCEDURE `check_internship_start_dates`()
BEGIN
    DECLARE v_duplicated INT DEFAULT 0;
    DECLARE v_message VARCHAR(128);

    SELECT COUNT(*) INTO v_duplicated
    FROM (
        SELECT 1
        FROM `LNM_stage`
        GROUP BY `id_etudiant`, `date_debut`
        HAVING COUNT(*) > 1
    ) AS duplicated_starts;

    IF v_duplicated > 0 THEN
        SET v_message = CONCAT('Stages a corriger avant migration : ', v_duplicated,
            ' couple(s) (etudiant, date de debut) en double (docs/prod.md)');
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_message;
    END IF;
END;;

DELIMITER ;

CALL `check_internship_start_dates`();
DROP PROCEDURE `check_internship_start_dates`;

-- Une seule instruction : MySQL applique tout ou rien.
ALTER TABLE `LNM_stage`
    MODIFY `intitule` VARCHAR(255) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL,
    DROP INDEX `SECONDARY`,
    ADD UNIQUE KEY `SECONDARY` (`id_etudiant`, `date_debut`);

-- Les coordonnées du centre d'une ville, jamais d'une adresse.
CREATE TABLE `LNM_city` (
    `id_city` INT NOT NULL AUTO_INCREMENT,
    `name` VARCHAR(38) NOT NULL,
    `country` VARCHAR(38) NOT NULL,
    `latitude` DECIMAL(9,6) NOT NULL,
    `longitude` DECIMAL(9,6) NOT NULL,
    PRIMARY KEY (`id_city`),
    UNIQUE KEY `SECONDARY` (`name`, `country`),
    CONSTRAINT `CK_city_latitude` CHECK (`latitude` BETWEEN -90 AND 90),
    CONSTRAINT `CK_city_longitude` CHECK (`longitude` BETWEEN -180 AND 180)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
