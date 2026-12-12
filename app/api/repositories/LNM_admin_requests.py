import copy

# Rôles autorisés à créer des étudiants (à adapter : ex. ajouter "responsable_etudes")
ADMIN_ROLES = ["Administrator Administrator"]


def requests(key: str):
    return copy.deepcopy(__requests[key])


# Requêtes d'administration des étudiants (création + affectation à une promo).
# Toutes sont exécutées dans UNE transaction par user/LNM_admin_requests.py (cf. db.connection.get_connection).
__requests = {

    "get_promos": {
        "request": """
                        SELECT LNM_promo.id_promo,
                               ExplicitSecondaryKs_LNM_promo.ExplicitSecondaryK AS "promo"
                        FROM LNM_promo
                        JOIN ExplicitSecondaryKs_LNM_promo ON ExplicitSecondaryKs_LNM_promo.id_promo = LNM_promo.id_promo
                    """,
        "allowedRolesRequester": ADMIN_ROLES,
    },

    "get_etudiants_identifiers": {
        "request": """
                        SELECT LNM_etudiant.id_etudiant,
                               LNM_etudiant.mail
                        FROM LNM_etudiant
                    """,
        "allowedRolesRequester": ADMIN_ROLES,
    },

    # Comptes créés comme le provisionnement CAS : intern_account = 0 et password NULL
    # => l'étudiant se connecte via CAS, son compte est retrouvé par son login.
    "insert_etudiant": {
        "request": """
                        INSERT INTO LNM_etudiant (nom, prenom, mail, login, intern_account, password, id_promo)
                        VALUES (%(nom)s, %(prenom)s, %(mail)s, NULL, 0, NULL, %(id_promo)s)
                    """,
        "params": {"nom": None, "prenom": None, "mail": None, "id_promo": None},
        "allowedRolesRequester": ADMIN_ROLES,
    },
}