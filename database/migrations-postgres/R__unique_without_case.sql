-- Comme les collations `_ci` de MySQL, l'unicité ne tient pas compte de la casse : un index sur
-- LOWER(...) double chaque contrainte d'unicité qui porte sur du texte. Les contraintes restent :
-- les vues ExplicitSecondaryKs_* et les « ON CONFLICT (...) » s'appuient sur elles.
-- Les index de `login` et `mail` des comptes sont dans V0.4.6.

CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_apc_apprentissage_critique
    ON APC_apprentissage_critique (LOWER(libelle_apprentissage));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_apc_competence
    ON APC_competence (LOWER(code_competence));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_apc_composante_essentielle
    ON APC_composante_essentielle (LOWER(libelle_composante_essentielle));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_apc_situation_professionnelle
    ON APC_situation_professionnelle (id_competence, LOWER(libelle_situation));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_etu_polypoint
    ON ETU_polypoint (LOWER(intitule), LOWER(tache), nb_point, LOWER(annee_universitaire));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_account_activation
    ON LNM_account_activation (LOWER(token_digest));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_administratif
    ON LNM_administratif (LOWER(nom), LOWER(prenom));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_calendar
    ON LNM_calendar (LOWER(url_name), id_etudiant, id_enseignant, id_administratif);
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_enseignant
    ON LNM_enseignant (LOWER(prenom), LOWER(nom));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_enseignant_responsabilite_dimensions
    ON LNM_enseignant_responsabilite_dimensions (id_enseignant_responsabilites, LOWER(dimension));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_etudiant
    ON LNM_etudiant (LOWER(nom), LOWER(prenom));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_evaluation_type
    ON LNM_evaluation_type (LOWER(evaluation_name));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_filiere
    ON LNM_filiere (LOWER(nom_filiere));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_groupe
    ON LNM_groupe (LOWER(nom_groupe));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_groupe_type
    ON LNM_groupe_type (LOWER(groupe_type));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_origine
    ON LNM_origine (LOWER(nom_etablissement), LOWER(nom_formation));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_project_pass_token_digest
    ON LNM_project_pass (LOWER(token_digest));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_promo
    ON LNM_promo (id_filiere, id_statut, annee, LOWER(site), LOWER(parcour));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_rendu_module
    ON LNM_rendu_module (LOWER(description), date, id_module);
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_responsabilite
    ON LNM_responsabilite (LOWER(type_objet));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_role
    ON LNM_role (LOWER(role));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_seance_type
    ON LNM_seance_type (LOWER(type));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_semestre
    ON LNM_semestre (LOWER(semestre));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_stage
    ON LNM_stage (LOWER(entreprise), LOWER(intitule));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_statut
    ON LNM_statut (LOWER(nom_statut));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_universite_nom
    ON LNM_universite (LOWER(nom));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_lnm_universite
    ON LNM_universite (LOWER(nom_court));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_maquette_discipline
    ON MAQUETTE_discipline (LOWER(nom));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_maquette_learning_unit
    ON MAQUETTE_learning_unit (LOWER(learning_unit_code), id_promo);
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_maquette_module
    ON MAQUETTE_module (LOWER(code_module));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_mob_filiere_quota
    ON MOB_filiere_quota (id_filiere, LOWER(annee_scolaire), id_semestre);
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_mob_partner_university
    ON MOB_partner_university (LOWER(code));
CREATE UNIQUE INDEX IF NOT EXISTS uq_ci_mob_partner_university_name_country
    ON MOB_partner_university (LOWER(name), LOWER(country));
