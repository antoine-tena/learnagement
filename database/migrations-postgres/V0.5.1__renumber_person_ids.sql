-- Portage PostgreSQL 17 de V0.5.1__renumber_person_ids.sql (learnagement#T-71, ADR 0003).
-- Renumérotation des personnes pour rendre les numéros disjoints sur LNM_enseignant,
-- LNM_administratif et LNM_etudiant. Les identifiants de LNM_enseignant restent inchangés ;
-- LNM_administratif puis LNM_etudiant sont décalés au-delà du maximum courant si un
-- recouvrement existe. S'arrête et liste toute référence inconnue.
-- Les clés étrangères sont rendues différables le temps du décalage (le parent et ses
-- enfants changent dans la même transaction), puis rétablies.

CREATE OR REPLACE FUNCTION renumber_person_ids() RETURNS VOID
LANGUAGE plpgsql
AS $$
DECLARE
    known_references CONSTANT TEXT[] := ARRAY[
        'lnm_account_activation.id_administratif',
        'lnm_administratif_as_role.id_administratif',
        'lnm_calendar.id_administratif',
        'class_absence.id_etudiant',
        'etu_classical_evaluation.id_etudiant',
        'etu_competence_evaluation.id_etudiant',
        'etu_polypoint.id_etudiant',
        'lnm_calendar.id_etudiant',
        'lnm_etudiant_as_groupe.id_etudiant',
        'lnm_rendu_module_as_etudiant.id_etudiant',
        'lnm_stage.id_etudiant',
        'mob_assignment.id_etudiant',
        'mob_wish.id_etudiant'
    ];
    unknown_references TEXT;
    foreign_key RECORD;
    id_offset INTEGER;
BEGIN
    -- 1. Refuser toute référence (clé étrangère ou colonne nommée) non connue vers
    --    LNM_administratif ou LNM_etudiant avant de modifier quoi que ce soit.
    SELECT string_agg(DISTINCT reference, ', ' ORDER BY reference)
    INTO unknown_references
    FROM (
        SELECT c.conrelid::regclass::TEXT || '.' || a.attname AS reference
        FROM pg_constraint c
        JOIN pg_attribute a ON a.attrelid = c.conrelid AND a.attnum = ANY (c.conkey)
        WHERE c.contype = 'f'
          AND c.confrelid IN ('lnm_administratif'::regclass, 'lnm_etudiant'::regclass)
        UNION
        SELECT col.table_name || '.' || col.column_name
        FROM information_schema.columns col
        JOIN information_schema.tables tab
          ON tab.table_schema = col.table_schema
         AND tab.table_name = col.table_name
         AND tab.table_type = 'BASE TABLE'
        WHERE col.table_schema = current_schema()
          AND col.column_name IN ('id_administratif', 'id_etudiant')
          AND col.table_name NOT IN ('lnm_administratif', 'lnm_etudiant')
    ) references_found
    WHERE reference <> ALL (known_references);

    IF unknown_references IS NOT NULL THEN
        RAISE EXCEPTION 'Unknown person ID references: %', unknown_references
            USING ERRCODE = '45000';
    END IF;

    -- Les clés étrangères vers les deux tables décalées deviennent différables.
    FOR foreign_key IN
        SELECT c.conrelid::regclass::TEXT AS table_name, c.conname AS constraint_name
        FROM pg_constraint c
        WHERE c.contype = 'f'
          AND c.confrelid IN ('lnm_administratif'::regclass, 'lnm_etudiant'::regclass)
    LOOP
        EXECUTE format(
            'ALTER TABLE %s ALTER CONSTRAINT %I DEFERRABLE INITIALLY DEFERRED',
            foreign_key.table_name, foreign_key.constraint_name
        );
    END LOOP;

    -- 2. Décalage de LNM_administratif si recouvrement avec enseignants ou étudiants.
    IF EXISTS (
        SELECT 1 FROM lnm_administratif a
        WHERE EXISTS (SELECT 1 FROM lnm_enseignant e WHERE e.id_enseignant = a.id_administratif)
           OR EXISTS (SELECT 1 FROM lnm_etudiant s WHERE s.id_etudiant = a.id_administratif)
    ) THEN
        SELECT GREATEST(
            COALESCE((SELECT MAX(id_enseignant) FROM lnm_enseignant), 0),
            COALESCE((SELECT MAX(id_administratif) FROM lnm_administratif), 0),
            COALESCE((SELECT MAX(id_etudiant) FROM lnm_etudiant), 0)
        ) INTO id_offset;

        UPDATE lnm_account_activation SET id_administratif = id_administratif + id_offset;
        UPDATE lnm_administratif_as_role SET id_administratif = id_administratif + id_offset;
        UPDATE lnm_calendar SET id_administratif = id_administratif + id_offset
         WHERE id_administratif IS NOT NULL;
        UPDATE lnm_administratif SET id_administratif = id_administratif + id_offset;
    END IF;

    -- 3. Décalage de LNM_etudiant si recouvrement avec enseignants ou administratifs.
    IF EXISTS (
        SELECT 1 FROM lnm_etudiant s
        WHERE EXISTS (SELECT 1 FROM lnm_enseignant e WHERE e.id_enseignant = s.id_etudiant)
           OR EXISTS (SELECT 1 FROM lnm_administratif a WHERE a.id_administratif = s.id_etudiant)
    ) THEN
        SELECT GREATEST(
            COALESCE((SELECT MAX(id_enseignant) FROM lnm_enseignant), 0),
            COALESCE((SELECT MAX(id_administratif) FROM lnm_administratif), 0),
            COALESCE((SELECT MAX(id_etudiant) FROM lnm_etudiant), 0)
        ) INTO id_offset;

        UPDATE class_absence SET id_etudiant = id_etudiant + id_offset;
        UPDATE etu_classical_evaluation SET id_etudiant = id_etudiant + id_offset;
        UPDATE etu_competence_evaluation SET id_etudiant = id_etudiant + id_offset;
        UPDATE etu_polypoint SET id_etudiant = id_etudiant + id_offset;
        UPDATE lnm_calendar SET id_etudiant = id_etudiant + id_offset
         WHERE id_etudiant IS NOT NULL;
        UPDATE lnm_etudiant_as_groupe SET id_etudiant = id_etudiant + id_offset;
        UPDATE lnm_rendu_module_as_etudiant SET id_etudiant = id_etudiant + id_offset;
        UPDATE lnm_stage SET id_etudiant = id_etudiant + id_offset;
        UPDATE mob_assignment SET id_etudiant = id_etudiant + id_offset;
        UPDATE mob_wish SET id_etudiant = id_etudiant + id_offset;
        UPDATE lnm_etudiant SET id_etudiant = id_etudiant + id_offset;
    END IF;

    -- Contrôle immédiat des clés étrangères, puis retour à leur état d'origine.
    SET CONSTRAINTS ALL IMMEDIATE;
    FOR foreign_key IN
        SELECT c.conrelid::regclass::TEXT AS table_name, c.conname AS constraint_name
        FROM pg_constraint c
        WHERE c.contype = 'f'
          AND c.confrelid IN ('lnm_administratif'::regclass, 'lnm_etudiant'::regclass)
    LOOP
        EXECUTE format(
            'ALTER TABLE %s ALTER CONSTRAINT %I NOT DEFERRABLE',
            foreign_key.table_name, foreign_key.constraint_name
        );
    END LOOP;
END;
$$;

SELECT renumber_person_ids();
DROP FUNCTION renumber_person_ids();
