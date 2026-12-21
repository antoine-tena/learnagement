-- Une note peut être décimale (learnagement#T-109) : DECIMAL(4,2), de 0 à 20, et une seule par
-- étudiant, module, type et date : la corriger la remplace.
-- Aucune note n'est effacée ni modifiée : une note hors de 0 à 20, ou deux notes pour la même
-- évaluation, arrêtent la migration avant tout changement (docs/prod.md).

DELIMITER ;;

DROP PROCEDURE IF EXISTS `check_classical_grades`;;

CREATE PROCEDURE `check_classical_grades`()
BEGIN
    DECLARE v_out_of_range INT DEFAULT 0;
    DECLARE v_duplicated INT DEFAULT 0;
    DECLARE v_message VARCHAR(128);

    SELECT COUNT(*) INTO v_out_of_range
    FROM `ETU_classical_evaluation`
    WHERE `evaluation` < 0 OR `evaluation` > 20;

    SELECT COUNT(*) INTO v_duplicated
    FROM (
        SELECT 1
        FROM `ETU_classical_evaluation`
        GROUP BY `id_etudiant`, `id_module`, `id_evaluation_type`, `date`
        HAVING COUNT(*) > 1
    ) AS duplicated_assessments;

    IF v_out_of_range > 0 OR v_duplicated > 0 THEN
        SET v_message = CONCAT('Notes a corriger avant migration : ', v_out_of_range,
            ' hors de 0-20, ', v_duplicated, ' en double (docs/prod.md)');
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_message;
    END IF;
END;;

DELIMITER ;

CALL `check_classical_grades`();
DROP PROCEDURE `check_classical_grades`;

-- Une seule instruction : MySQL applique tout ou rien.
ALTER TABLE `ETU_classical_evaluation`
    MODIFY `evaluation` DECIMAL(4,2) NOT NULL,
    DROP INDEX `SECONDARY`,
    ADD UNIQUE KEY `SECONDARY` (`id_etudiant`, `id_module`, `id_evaluation_type`, `date`),
    ADD CONSTRAINT `CK_classical_evaluation_range` CHECK (`evaluation` BETWEEN 0 AND 20);
