"""Les requêtes d'un ajout d'étudiants, toutes dans la même transaction (`db.connection`)."""

# Le rôle de l'administrateur est le nom explicite de son compte.
ADMINISTRATOR_ROLE = "Administrator Administrator"
ADMIN_ROLES = [ADMINISTRATOR_ROLE]

GET_PROMOS = """
    SELECT LNM_promo.id_promo,
           ExplicitSecondaryKs_LNM_promo.ExplicitSecondaryK AS promo
    FROM LNM_promo
    JOIN ExplicitSecondaryKs_LNM_promo
        ON ExplicitSecondaryKs_LNM_promo.id_promo = LNM_promo.id_promo
"""

GET_STUDENTS_IDENTIFIERS = """
    SELECT LNM_etudiant.id_etudiant,
           LNM_etudiant.mail
    FROM LNM_etudiant
"""

# Une personne n'est que dans une des trois tables de personnes (V0.4.3) : un mail déjà pris
# par un enseignant ou un administratif ne peut pas devenir celui d'un étudiant.
GET_OTHER_PEOPLE_MAILS = """
    SELECT mail FROM LNM_enseignant
    UNION
    SELECT mail FROM LNM_administratif
"""

# Comptes créés comme le provisionnement CAS : intern_account = 0 et password NULL
# => l'étudiant se connecte via CAS, son compte est retrouvé par son login.
INSERT_STUDENT = """
    INSERT INTO LNM_etudiant (nom, prenom, mail, login, intern_account, password, id_promo)
    VALUES (%(nom)s, %(prenom)s, %(mail)s, NULL, 0, NULL, %(id_promo)s)
"""
