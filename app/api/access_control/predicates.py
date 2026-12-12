def is_current_user_module_participant(user, params) -> bool:
    """L'étudiant connecté suit-il ce module ?"""
    if user.main_role != "etudiant":
        return False

    # import local pour éviter l'import circulaire
    # (dependencies -> checker -> rules -> predicates -> dependencies)
    from api.dependencies import db_request
    from models.request import SQLRequest

    rows = db_request(user, SQLRequest(
        request="""
            SELECT 1
            FROM MAQUETTE_module_as_learning_unit malu
            JOIN MAQUETTE_learning_unit lu ON lu.id_learning_unit = malu.id_learning_unit
            JOIN LNM_etudiant e ON e.id_promo = lu.id_promo
            WHERE malu.id_module = %(id_module)s
              AND e.id_etudiant  = %(id_etudiant)s
            LIMIT 1
        """,
        params={"id_module": params["id_module"], "id_etudiant": user.id},
        allowedRolesRequester="connected_user",   # règle string : pas de récursion
    ))
    return bool(rows)

def is_current_user_module_responsible(user, params) -> bool:
    """L'enseignant connecté est-il responsable de ce module ?"""
    if user is None or user.main_role != "enseignant":
        return False

    id_module = (params or {}).get("id_module")
    if id_module is None:
        return False

    # imports locaux : dependencies -> checker -> rules -> predicates -> dependencies
    from api.dependencies import db_request
    from models.request import SQLRequest

    rows = db_request(user, SQLRequest(
        request="""
            SELECT 1
            FROM MAQUETTE_module
            WHERE id_module = %(id_module)s
              AND id_responsable = %(id_user)s
            LIMIT 1
        """,
        params={"id_module": id_module, "id_user": user.id},
        allowedRolesRequester="connected_user",   # règle string : pas de récursion
    ))
    return bool(rows)

def is_current_user_internship_responsible_for_student(user, params) -> bool:
    """L'enseignant connecté a-t-il une responsabilité « stage » qui couvre
    la filière et l'année de la promo réelle de l'étudiant ?"""
    if user is None or user.main_role != "enseignant":
        return False

    id_etudiant = (params or {}).get("id_etudiant")
    if id_etudiant is None:
        return False

    # imports locaux : dependencies -> checker -> rules -> predicates -> dependencies
    from api.dependencies import db_request
    from models.request import SQLRequest

    rows = db_request(user, SQLRequest(
        request="""
            SELECT f.nom_filiere AS filiere, p.annee AS annee
            FROM LNM_etudiant e
            JOIN LNM_promo p   ON p.id_promo   = e.id_promo
            JOIN LNM_filiere f ON f.id_filiere = p.id_filiere
            WHERE e.id_etudiant = %(id_etudiant)s
        """,
        params={"id_etudiant": id_etudiant},
        allowedRolesRequester="connected_user",   # règle string : pas de récursion
    ))
    if not rows:
        return False  # étudiant inconnu

    return internship_responsibility_covers(user, rows[0]["filiere"], rows[0]["annee"])


def internship_responsibility_covers(user, filiere, annee) -> bool:
    """Une responsabilité « stage » de l'utilisateur couvre-t-elle cette filière et cette année ?
    Règle partagée par la création de stage et la liste des étudiants affectables."""
    from access_control.responsibilities import has_any_of_responsibilities
    from access_control.types import Responsibility

    scope = {"filiere": str(filiere), "annee": str(annee)}
    return has_any_of_responsibilities(
        user, [Responsibility(type_objet="stage", dimensions=scope)]
    )


def is_current_user_filiere_responsible(user, params) -> bool:
    """L'utilisateur a-t-il une responsabilité « filiere » qui couvre la filière
    demandée (params["nom_filiere"]) ?"""
    if user is None:
        return False

    nom_filiere = (params or {}).get("nom_filiere")
    if not nom_filiere:
        return False

    return filiere_responsibility_covers(user, nom_filiere)


def filiere_responsibility_covers(user, filiere) -> bool:
    """Une responsabilité « filiere » de l'utilisateur couvre-t-elle cette filière ?
    Une responsabilité sans dimension (ou de type « all ») couvre toutes les filières ;
    une responsabilité restreinte à une année ne couvre pas la filière entière."""
    from access_control.responsibilities import has_any_of_responsibilities
    from access_control.types import Responsibility

    return has_any_of_responsibilities(
        user, [Responsibility(type_objet="filiere", dimensions={"filiere": str(filiere)})]
    )
