-- Noms de tables et de colonnes sans accent ni pluriel, pour que le SQL de l'API passe
-- aussi sur PostgreSQL (repris de V0.5.0_migration_step_2_postgre de upstream/dev, learnagement#T-93).
SET NAMES utf8mb4;

ALTER TABLE `LNM_stage` CHANGE `intitulé` `intitule` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL;

RENAME TABLE `MOB_filiere_quotas` TO `MOB_filiere_quota`;
ALTER TABLE `MOB_filiere_quota` CHANGE `id_quota` `id_filiere_quota` INT NOT NULL AUTO_INCREMENT;

RENAME TABLE `MOB_wishes` TO `MOB_wish`;
