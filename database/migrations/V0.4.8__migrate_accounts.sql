-- Migration de données : crée un compte dans `LNM_account` par personne existante.
-- S'arrête et liste les doublons s'il en reste (cf. `database/tools/people_in_several_tables.sql`),
-- sans en choisir un.

DELIMITER ;;

DROP PROCEDURE IF EXISTS `migrate_people_to_accounts`;;

CREATE PROCEDURE `migrate_people_to_accounts`()
BEGIN
    DECLARE v_done INT DEFAULT FALSE;
    DECLARE v_id INT;
    DECLARE v_login VARCHAR(50);
    DECLARE v_mail VARCHAR(50);

    DECLARE cur_admin CURSOR FOR
        SELECT `id_administratif`, `login`, `mail`
        FROM `LNM_administratif`
        WHERE `id_account` IS NULL;

    DECLARE cur_enseignant CURSOR FOR
        SELECT `id_enseignant`, `login`, `mail`
        FROM `LNM_enseignant`
        WHERE `id_account` IS NULL;

    DECLARE cur_etudiant CURSOR FOR
        SELECT `id_etudiant`, `login`, `mail`
        FROM `LNM_etudiant`
        WHERE `id_account` IS NULL;

    DECLARE CONTINUE HANDLER FOR NOT FOUND SET v_done = TRUE;

    IF EXISTS (
        SELECT 1 FROM `LNM_administratif` a
        JOIN `LNM_enseignant` e ON e.`login` = a.`login` OR e.`mail` = a.`mail`
        UNION ALL
        SELECT 1 FROM `LNM_administratif` a
        JOIN `LNM_etudiant` s ON s.`login` = a.`login` OR s.`mail` = a.`mail`
        UNION ALL
        SELECT 1 FROM `LNM_enseignant` e
        JOIN `LNM_etudiant` s ON s.`login` = e.`login` OR s.`mail` = e.`mail`
    ) THEN
        SELECT 'administratif-enseignant' AS `tables`, a.`id_administratif` AS `id_first`, e.`id_enseignant` AS `id_second`
        FROM `LNM_administratif` a
        JOIN `LNM_enseignant` e ON e.`login` = a.`login` OR e.`mail` = a.`mail`
        UNION ALL
        SELECT 'administratif-etudiant', a.`id_administratif`, s.`id_etudiant`
        FROM `LNM_administratif` a
        JOIN `LNM_etudiant` s ON s.`login` = a.`login` OR s.`mail` = a.`mail`
        UNION ALL
        SELECT 'enseignant-etudiant', e.`id_enseignant`, s.`id_etudiant`
        FROM `LNM_enseignant` e
        JOIN `LNM_etudiant` s ON s.`login` = e.`login` OR s.`mail` = e.`mail`;

        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'duplicate person across people tables; resolve with database/tools/people_in_several_tables.sql before migrating accounts';
    END IF;

    BEGIN
        DECLARE EXIT HANDLER FOR SQLEXCEPTION
        BEGIN
            ROLLBACK;
            RESIGNAL;
        END;

        START TRANSACTION;

        SET v_done = FALSE;
        OPEN cur_admin;
        admin_loop: LOOP
            FETCH cur_admin INTO v_id, v_login, v_mail;
            IF v_done THEN
                LEAVE admin_loop;
            END IF;
            INSERT INTO `LNM_account` (`login`, `mail`, `person_kind`)
            VALUES (v_login, LOWER(v_mail), 'administratif');
            UPDATE `LNM_administratif`
            SET `id_account` = LAST_INSERT_ID()
            WHERE `id_administratif` = v_id;
        END LOOP;
        CLOSE cur_admin;

        SET v_done = FALSE;
        OPEN cur_enseignant;
        enseignant_loop: LOOP
            FETCH cur_enseignant INTO v_id, v_login, v_mail;
            IF v_done THEN
                LEAVE enseignant_loop;
            END IF;
            INSERT INTO `LNM_account` (`login`, `mail`, `person_kind`)
            VALUES (v_login, LOWER(v_mail), 'enseignant');
            UPDATE `LNM_enseignant`
            SET `id_account` = LAST_INSERT_ID()
            WHERE `id_enseignant` = v_id;
        END LOOP;
        CLOSE cur_enseignant;

        SET v_done = FALSE;
        OPEN cur_etudiant;
        etudiant_loop: LOOP
            FETCH cur_etudiant INTO v_id, v_login, v_mail;
            IF v_done THEN
                LEAVE etudiant_loop;
            END IF;
            INSERT INTO `LNM_account` (`login`, `mail`, `person_kind`)
            VALUES (v_login, LOWER(v_mail), 'etudiant');
            UPDATE `LNM_etudiant`
            SET `id_account` = LAST_INSERT_ID()
            WHERE `id_etudiant` = v_id;
        END LOOP;
        CLOSE cur_etudiant;

        COMMIT;
    END;
END;;

DELIMITER ;

CALL `migrate_people_to_accounts`();
DROP PROCEDURE IF EXISTS `migrate_people_to_accounts`;
