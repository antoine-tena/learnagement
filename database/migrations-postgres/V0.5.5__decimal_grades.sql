-- Une note peut être décimale (learnagement#T-109) : NUMERIC(4,2), de 0 à 20, et une seule par
-- étudiant, module, type et date. Aucune note n'est effacée ni modifiée : une note hors de 0 à 20,
-- ou deux notes pour la même évaluation, arrêtent la migration avant tout changement.

DO $$
DECLARE
    out_of_range INTEGER;
    duplicated INTEGER;
BEGIN
    SELECT count(*) INTO out_of_range
    FROM ETU_classical_evaluation
    WHERE evaluation < 0 OR evaluation > 20;

    SELECT count(*) INTO duplicated
    FROM (
        SELECT 1
        FROM ETU_classical_evaluation
        GROUP BY id_etudiant, id_module, id_evaluation_type, date
        HAVING count(*) > 1
    ) AS duplicated_assessments;

    IF out_of_range > 0 OR duplicated > 0 THEN
        RAISE EXCEPTION 'Notes a corriger avant migration : % hors de 0-20, % en double (docs/prod.md)',
            out_of_range, duplicated
            USING ERRCODE = '45000';
    END IF;
END
$$;

ALTER TABLE ETU_classical_evaluation
    ALTER COLUMN evaluation TYPE NUMERIC(4, 2),
    DROP CONSTRAINT secondary_etu_classical_evaluation,
    ADD CONSTRAINT secondary_etu_classical_evaluation
        UNIQUE (id_etudiant, id_module, id_evaluation_type, date),
    ADD CONSTRAINT CK_classical_evaluation_range CHECK (evaluation BETWEEN 0 AND 20);
