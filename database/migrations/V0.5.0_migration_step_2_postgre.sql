SET NAMES utf8mb4;

ALTER TABLE `LNM_stage` CHANGE `intitulé` `intitule` VARCHAR(50) CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci NOT NULL;

RENAME TABLE `learnagement`.`MOB_filiere_quotas` TO `learnagement`.`MOB_filiere_quota`;
ALTER TABLE `MOB_filiere_quota` CHANGE `id_quota` `id_filiere_quota` INT NOT NULL AUTO_INCREMENT;

RENAME TABLE `learnagement`.`MOB_wishes` TO `learnagement`.`MOB_wish`;
