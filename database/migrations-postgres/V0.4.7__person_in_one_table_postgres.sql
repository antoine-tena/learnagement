-- Portage PostgreSQL 17 de V0.4.3__person_in_one_table.sql (learnagement#T-39).
-- Une personne (login ou mail, comparaison insensible à la casse) ne peut exister
-- que dans une seule des tables LNM_administratif, LNM_enseignant, LNM_etudiant.

CREATE OR REPLACE FUNCTION assert_person_in_one_table(
    person_table VARCHAR(20),
    person_login VARCHAR(50),
    person_mail VARCHAR(50)
) RETURNS VOID
LANGUAGE plpgsql
AS $$
BEGIN
    IF (person_table <> 'administratif' AND EXISTS (
            SELECT 1 FROM LNM_administratif
            WHERE (person_login IS NOT NULL AND LOWER(login) = LOWER(person_login))
               OR (person_mail IS NOT NULL AND LOWER(mail) = LOWER(person_mail))))
       OR (person_table <> 'enseignant' AND EXISTS (
            SELECT 1 FROM LNM_enseignant
            WHERE (person_login IS NOT NULL AND LOWER(login) = LOWER(person_login))
               OR (person_mail IS NOT NULL AND LOWER(mail) = LOWER(person_mail))))
       OR (person_table <> 'etudiant' AND EXISTS (
            SELECT 1 FROM LNM_etudiant
            WHERE (person_login IS NOT NULL AND LOWER(login) = LOWER(person_login))
               OR (person_mail IS NOT NULL AND LOWER(mail) = LOWER(person_mail))))
    THEN
        RAISE EXCEPTION 'person already in another people table (login or mail)'
            USING ERRCODE = '45000';
    END IF;
END;
$$;

CREATE OR REPLACE FUNCTION trg_assert_person_in_one_table()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    IF TG_OP = 'INSERT'
       OR NEW.login IS DISTINCT FROM OLD.login
       OR NEW.mail IS DISTINCT FROM OLD.mail
    THEN
        PERFORM assert_person_in_one_table(TG_ARGV[0], NEW.login, NEW.mail);
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER administratif_in_one_table_insert
    BEFORE INSERT ON LNM_administratif
    FOR EACH ROW EXECUTE FUNCTION trg_assert_person_in_one_table('administratif');

CREATE TRIGGER administratif_in_one_table_update
    BEFORE UPDATE ON LNM_administratif
    FOR EACH ROW EXECUTE FUNCTION trg_assert_person_in_one_table('administratif');

CREATE TRIGGER enseignant_in_one_table_insert
    BEFORE INSERT ON LNM_enseignant
    FOR EACH ROW EXECUTE FUNCTION trg_assert_person_in_one_table('enseignant');

CREATE TRIGGER enseignant_in_one_table_update
    BEFORE UPDATE ON LNM_enseignant
    FOR EACH ROW EXECUTE FUNCTION trg_assert_person_in_one_table('enseignant');

CREATE TRIGGER etudiant_in_one_table_insert
    BEFORE INSERT ON LNM_etudiant
    FOR EACH ROW EXECUTE FUNCTION trg_assert_person_in_one_table('etudiant');

CREATE TRIGGER etudiant_in_one_table_update
    BEFORE UPDATE ON LNM_etudiant
    FOR EACH ROW EXECUTE FUNCTION trg_assert_person_in_one_table('etudiant');
