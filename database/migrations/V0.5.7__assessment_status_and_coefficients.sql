-- Une évaluation porte un état (learnagement#T-207) : la note existe si et seulement si l'état est
-- « graded » (noté). Les lignes existantes deviennent « graded », sans changer de note.
-- Coefficients (learnagement#T-124) d'une évaluation dans son module et d'un module dans son UE,
-- facultatifs : un coefficient manquant n'a pas de ligne.

-- Une seule instruction : MySQL applique tout ou rien.
ALTER TABLE `ETU_classical_evaluation`
    ADD COLUMN `assessment_status` VARCHAR(20) NOT NULL DEFAULT 'graded',
    MODIFY `evaluation` DECIMAL(4,2) NULL,
    ADD CONSTRAINT `CK_classical_evaluation_status` CHECK (`assessment_status` IN
        ('graded', 'excused_absence', 'unexcused_absence', 'exempted')),
    ADD CONSTRAINT `CK_classical_evaluation_graded`
        CHECK ((`assessment_status` = 'graded') = (`evaluation` IS NOT NULL));

CREATE TABLE `LNM_assessment_coefficient` (
    `id_module` int NOT NULL,
    `id_evaluation_type` int NOT NULL,
    `date` datetime NOT NULL,
    `coefficient` DECIMAL(5,2) NOT NULL,
    PRIMARY KEY (`id_module`, `id_evaluation_type`, `date`),
    CONSTRAINT `FK_assessment_coefficient_as_module` FOREIGN KEY (`id_module`)
        REFERENCES `MAQUETTE_module` (`id_module`) ON DELETE CASCADE,
    CONSTRAINT `FK_assessment_coefficient_as_type` FOREIGN KEY (`id_evaluation_type`)
        REFERENCES `LNM_evaluation_type` (`id_evaluation_type`) ON DELETE RESTRICT,
    CONSTRAINT `CK_assessment_coefficient_positive` CHECK (`coefficient` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

CREATE TABLE `MAQUETTE_module_coefficient` (
    `id_module` int NOT NULL,
    `id_learning_unit` int NOT NULL,
    `coefficient` DECIMAL(5,2) NOT NULL,
    PRIMARY KEY (`id_module`, `id_learning_unit`),
    CONSTRAINT `FK_module_coefficient_as_module_in_unit`
        FOREIGN KEY (`id_module`, `id_learning_unit`)
        REFERENCES `MAQUETTE_module_as_learning_unit` (`id_module`, `id_learning_unit`)
        ON DELETE CASCADE,
    CONSTRAINT `CK_module_coefficient_positive` CHECK (`coefficient` > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
