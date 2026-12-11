-- Conservation des données personnelles (learnagement#T-73) :
-- date de fin de la dernière année d'inscription et horodatage UTC d'anonymisation.
ALTER TABLE `LNM_etudiant`
    ADD COLUMN `date_fin_scolarite` DATE NULL DEFAULT NULL COMMENT 'Fin de la dernière année d''inscription (Europe/Paris)' AFTER `id_origine`,
    ADD COLUMN `anonymized_at` DATETIME NULL DEFAULT NULL COMMENT 'Horodatage UTC de l''anonymisation RGPD' AFTER `date_fin_scolarite`,
    ADD KEY `idx_etudiant_retention` (`date_fin_scolarite`, `anonymized_at`);
