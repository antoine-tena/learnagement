-- Phase de saisie des vœux de mobilité (learnagement#T-112).
-- Une seule ligne : `wishes_closed_at` (UTC) vide, la saisie est ouverte. Les écritures de vœux
-- la verrouillent, la clôture la remplit, le lancement d'une campagne la vide.

CREATE TABLE IF NOT EXISTS `MOB_campaign` (
    `id_campaign` TINYINT NOT NULL,
    `wishes_closed_at` DATETIME NULL DEFAULT NULL,
    `wishes_closed_by` INT NULL DEFAULT NULL COMMENT 'Numéro de la personne qui a clos',
    PRIMARY KEY (`id_campaign`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

INSERT IGNORE INTO `MOB_campaign` (`id_campaign`) VALUES (1);
