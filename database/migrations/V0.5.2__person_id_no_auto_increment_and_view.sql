-- Attribution des numéros de personnes par l'API (learnagement#T-71, ADR 0003).
-- Migration de schéma seule : retire AUTO_INCREMENT des trois tables de personnes
-- et crée la vue `account_id` réunissant tous les numéros (UNION ALL pour détecter
-- les doublons éventuels).

SET FOREIGN_KEY_CHECKS = 0;

ALTER TABLE `LNM_etudiant`
    MODIFY COLUMN `id_etudiant` INT NOT NULL;

ALTER TABLE `LNM_enseignant`
    MODIFY COLUMN `id_enseignant` INT NOT NULL;

ALTER TABLE `LNM_administratif`
    MODIFY COLUMN `id_administratif` INT NOT NULL;

SET FOREIGN_KEY_CHECKS = 1;

CREATE OR REPLACE VIEW `account_id` AS
SELECT `id_etudiant` AS `id`, 'LNM_etudiant' AS `source_table`
FROM `LNM_etudiant`
UNION ALL
SELECT `id_enseignant` AS `id`, 'LNM_enseignant' AS `source_table`
FROM `LNM_enseignant`
UNION ALL
SELECT `id_administratif` AS `id`, 'LNM_administratif' AS `source_table`
FROM `LNM_administratif`;
