"""Les requêtes d'un ajout d'étudiants, toutes dans la même transaction (`db.connection`)."""

from access_control.rules import get_route_rule

# Le rôle de l'administrateur est le nom explicite de son compte.
ADMIN_ROLES = get_route_rule("POST", "/admin/etudiants/")

GET_PROMOS = """
    SELECT LNM_promo.id_promo,
           ExplicitSecondaryKs_LNM_promo."ExplicitSecondaryK" AS "promo"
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
    INSERT INTO LNM_etudiant
        (id_etudiant, nom, prenom, mail, login, intern_account, password, id_promo)
    VALUES
        (%(id_etudiant)s, %(nom)s, %(prenom)s, %(mail)s, NULL, 0, NULL, %(id_promo)s)
"""

# Lues par l'extraction des droits (`system.access_auth`)
ACCESS_QUERIES = {
    name: {"request": sql, "allowedRolesRequester": ADMIN_ROLES}
    for name, sql in (
        ("get_promos", GET_PROMOS),
        ("get_students_identifiers", GET_STUDENTS_IDENTIFIERS),
        ("get_other_people_mails", GET_OTHER_PEOPLE_MAILS),
        ("insert_student", INSERT_STUDENT),
    )
}
