-- Renumérotation des personnes pour rendre les numéros disjoints sur LNM_enseignant,
-- LNM_administratif et LNM_etudiant (learnagement#T-71, ADR 0003).
-- Migration de données seule : les IDs de LNM_enseignant restent inchangés (rôles et
-- responsabilités intacts) ; LNM_administratif puis LNM_etudiant sont décalés au-delà
-- du maximum courant si un recouvrement existe. S'arrête et liste toute référence inconnue.

DELIMITER ;;

DROP PROCEDURE IF EXISTS `renumber_person_ids`;;

CREATE PROCEDURE `renumber_person_ids`()
BEGIN
    DECLARE v_unknown TEXT DEFAULT NULL;
    DECLARE v_admin_overlap INT DEFAULT 0;
    DECLARE v_student_overlap INT DEFAULT 0;
    DECLARE v_offset INT DEFAULT 0;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        SET FOREIGN_KEY_CHECKS = 1;
        RESIGNAL;
    END;

    -- 1. Contrôle : refuser toute référence (clé étrangère ou colonne nommée) non connue
    --    vers LNM_administratif ou LNM_etudiant avant de modifier quoi que ce soit.
    SELECT GROUP_CONCAT(DISTINCT ref_name ORDER BY ref_name SEPARATOR ', ')
    INTO v_unknown
    FROM (
        SELECT CONCAT(kcu.TABLE_NAME, '.', kcu.COLUMN_NAME) AS ref_name
        FROM INFORMATION_SCHEMA.KEY_COLUMN_USAGE kcu
        WHERE kcu.REFERENCED_TABLE_SCHEMA = DATABASE()
          AND kcu.REFERENCED_TABLE_NAME IN ('LNM_administratif', 'LNM_etudiant')
        UNION
        SELECT CONCAT(c.TABLE_NAME, '.', c.COLUMN_NAME) AS ref_name
        FROM INFORMATION_SCHEMA.COLUMNS c
        JOIN INFORMATION_SCHEMA.TABLES t
          ON t.TABLE_SCHEMA = c.TABLE_SCHEMA
         AND t.TABLE_NAME = c.TABLE_NAME
         AND t.TABLE_TYPE = 'BASE TABLE'
        WHERE c.TABLE_SCHEMA = DATABASE()
          AND c.COLUMN_NAME IN ('id_administratif', 'id_etudiant')
          AND c.TABLE_NAME NOT IN ('LNM_administratif', 'LNM_etudiant')
    ) refs
    WHERE ref_name NOT IN (
        'LNM_account_activation.id_administratif',
        'LNM_administratif_as_role.id_administratif',
        'LNM_calendar.id_administratif',
        'CLASS_absence.id_etudiant',
        'ETU_classical_evaluation.id_etudiant',
        'ETU_competence_evaluation.id_etudiant',
        'ETU_polypoint.id_etudiant',
        'LNM_calendar.id_etudiant',
        'LNM_etudiant_as_groupe.id_etudiant',
        'LNM_rendu_module_as_etudiant.id_etudiant',
        'LNM_stage.id_etudiant',
        'MOB_assignment.id_etudiant',
        'MOB_wishes.id_etudiant'
    );

    IF v_unknown IS NOT NULL THEN
        SET @err_msg = LEFT(CONCAT('Unknown person ID references: ', v_unknown), 128);
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = @err_msg;
    END IF;

    -- 2. Décalage de LNM_administratif si recouvrement avec enseignants ou étudiants.
    SELECT COUNT(*) INTO v_admin_overlap
    FROM `LNM_administratif` a
    WHERE EXISTS (SELECT 1 FROM `LNM_enseignant` e WHERE e.id_enseignant = a.id_administratif)
       OR EXISTS (SELECT 1 FROM `LNM_etudiant` s WHERE s.id_etudiant = a.id_administratif);

    IF v_admin_overlap > 0 THEN
        SELECT GREATEST(
            COALESCE((SELECT MAX(id_enseignant) FROM `LNM_enseignant`), 0),
            COALESCE((SELECT MAX(id_administratif) FROM `LNM_administratif`), 0),
            COALESCE((SELECT MAX(id_etudiant) FROM `LNM_etudiant`), 0)
        ) INTO v_offset;

        SET FOREIGN_KEY_CHECKS = 0;

        UPDATE `LNM_account_activation`
           SET `id_administratif` = `id_administratif` + v_offset
         ORDER BY `id_administratif` DESC;
        UPDATE `LNM_administratif_as_role`
           SET `id_administratif` = `id_administratif` + v_offset
         ORDER BY `id_administratif` DESC;
        UPDATE `LNM_calendar`
           SET `id_administratif` = `id_administratif` + v_offset
         WHERE `id_administratif` IS NOT NULL
         ORDER BY `id_administratif` DESC;
        UPDATE `LNM_administratif`
           SET `id_administratif` = `id_administratif` + v_offset
         ORDER BY `id_administratif` DESC;

        SET FOREIGN_KEY_CHECKS = 1;
    END IF;

    -- 3. Décalage de LNM_etudiant si recouvrement avec enseignants ou administratifs.
    SELECT COUNT(*) INTO v_student_overlap
    FROM `LNM_etudiant` s
    WHERE EXISTS (SELECT 1 FROM `LNM_enseignant` e WHERE e.id_enseignant = s.id_etudiant)
       OR EXISTS (SELECT 1 FROM `LNM_administratif` a WHERE a.id_administratif = s.id_etudiant);

    IF v_student_overlap > 0 THEN
        SELECT GREATEST(
            COALESCE((SELECT MAX(id_enseignant) FROM `LNM_enseignant`), 0),
            COALESCE((SELECT MAX(id_administratif) FROM `LNM_administratif`), 0),
            COALESCE((SELECT MAX(id_etudiant) FROM `LNM_etudiant`), 0)
        ) INTO v_offset;

        SET FOREIGN_KEY_CHECKS = 0;

        UPDATE `CLASS_absence`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;
        UPDATE `ETU_classical_evaluation`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;
        UPDATE `ETU_competence_evaluation`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;
        UPDATE `ETU_polypoint`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;
        UPDATE `LNM_calendar`
           SET `id_etudiant` = `id_etudiant` + v_offset
         WHERE `id_etudiant` IS NOT NULL
         ORDER BY `id_etudiant` DESC;
        UPDATE `LNM_etudiant_as_groupe`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;
        UPDATE `LNM_rendu_module_as_etudiant`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;
        UPDATE `LNM_stage`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;
        UPDATE `MOB_assignment`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;
        UPDATE `MOB_wishes`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;
        UPDATE `LNM_etudiant`
           SET `id_etudiant` = `id_etudiant` + v_offset
         ORDER BY `id_etudiant` DESC;

        SET FOREIGN_KEY_CHECKS = 1;
    END IF;
END;;

DELIMITER ;

CALL `renumber_person_ids`();
DROP PROCEDURE `renumber_person_ids`;
