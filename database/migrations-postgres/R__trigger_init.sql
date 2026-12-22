-- Migration répétable Flyway : triggers de génération de séquences et séances (PostgreSQL 17).
-- Portage à l'identique de database/migrations/R__trigger_init.sql (learnagement#T-39) : comme
-- sous MySQL, une insertion complète toutes les séquences et séances qui manquent, pas seulement
-- celles de la ligne insérée (un groupe ajouté après coup reçoit ainsi ses séances).

CREATE OR REPLACE FUNCTION fn_generate_sequence_from_sequencage()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO MAQUETTE_module_sequence (
        id_module_sequencage,
        numero_ordre,
        id_intervenant_principal,
        commentaire
    )
    SELECT
        s.id_module_sequencage,
        orders,
        s.id_intervenant_principal,
        NULL
    FROM MAQUETTE_module_sequencage AS s
    CROSS JOIN LATERAL generate_series(1, LEAST(s.nombre, 39)) AS orders
    WHERE NOT EXISTS (
        SELECT 1 FROM MAQUETTE_module_sequence AS existing
        WHERE existing.id_module_sequencage = s.id_module_sequencage
          AND existing.numero_ordre = orders
    )
    ON CONFLICT (id_module_sequencage, numero_ordre) DO NOTHING;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS generate_sequence_from_sequencage ON MAQUETTE_module_sequencage;
CREATE TRIGGER generate_sequence_from_sequencage
    AFTER INSERT ON MAQUETTE_module_sequencage
    FOR EACH ROW EXECUTE FUNCTION fn_generate_sequence_from_sequencage();

CREATE OR REPLACE FUNCTION fn_update_sequence_intervenant_from_sequencage()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE MAQUETTE_module_sequence
    SET id_intervenant_principal = NEW.id_intervenant_principal
    WHERE id_module_sequencage = NEW.id_module_sequencage;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS update_sequence_intervenant_from_sequencage ON MAQUETTE_module_sequencage;
CREATE TRIGGER update_sequence_intervenant_from_sequencage
    AFTER UPDATE ON MAQUETTE_module_sequencage
    FOR EACH ROW EXECUTE FUNCTION fn_update_sequence_intervenant_from_sequencage();

CREATE OR REPLACE FUNCTION fn_generate_seance_from_sequence()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO CLASS_session (id_module_sequence, id_groupe, id_enseignant)
    SELECT
        ms.id_module_sequence,
        g.id_groupe,
        ms.id_intervenant_principal
    FROM MAQUETTE_module_sequence AS ms
    JOIN MAQUETTE_module_sequencage AS seq
        ON seq.id_module_sequencage = ms.id_module_sequencage
    JOIN MAQUETTE_module AS m
        ON m.id_module = seq.id_module
    JOIN MAQUETTE_module_as_learning_unit AS mlu
        ON mlu.id_module = m.id_module
    JOIN MAQUETTE_learning_unit AS lu
        ON lu.id_learning_unit = mlu.id_learning_unit
    JOIN LNM_promo AS p
        ON p.id_promo = lu.id_promo
    JOIN LNM_groupe AS g
        ON g.id_promo = p.id_promo
       AND g.id_groupe_type = seq.id_groupe_type
    WHERE NOT EXISTS (
        SELECT 1 FROM CLASS_session AS existing
        WHERE existing.id_module_sequence = ms.id_module_sequence
          AND existing.id_groupe = g.id_groupe
    )
    ON CONFLICT (id_module_sequence, id_groupe) DO NOTHING;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS generate_seance_from_sequence ON MAQUETTE_module_sequence;
CREATE TRIGGER generate_seance_from_sequence
    AFTER INSERT ON MAQUETTE_module_sequence
    FOR EACH ROW EXECUTE FUNCTION fn_generate_seance_from_sequence();

CREATE OR REPLACE FUNCTION fn_update_session_intervenant_from_sequence()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    UPDATE CLASS_session
    SET id_enseignant = NEW.id_intervenant_principal
    WHERE id_module_sequence = NEW.id_module_sequence;
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS update_session_intervenant_from_sequence ON MAQUETTE_module_sequence;
CREATE TRIGGER update_session_intervenant_from_sequence
    AFTER UPDATE ON MAQUETTE_module_sequence
    FOR EACH ROW EXECUTE FUNCTION fn_update_session_intervenant_from_sequence();
