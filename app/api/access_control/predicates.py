from models.user import User


def is_current_user_module_participant(user: User, params: dict) -> bool:
    """L'étudiant connecté suit-il ce module ?"""
    if user.main_role != "etudiant":
        return False

    # import local pour éviter l'import circulaire
    # (dependencies -> checker -> rules -> predicates -> dependencies)
    from api.dependencies import db_request
    from models.request import SQLRequest

    rows = db_request(
        user,
        SQLRequest(
            request="""
            SELECT 1
            FROM MAQUETTE_module_as_learning_unit
            JOIN MAQUETTE_learning_unit
              ON MAQUETTE_learning_unit.id_learning_unit
               = MAQUETTE_module_as_learning_unit.id_learning_unit
            JOIN LNM_etudiant ON LNM_etudiant.id_promo = MAQUETTE_learning_unit.id_promo
            WHERE MAQUETTE_module_as_learning_unit.id_module = %(id_module)s
              AND LNM_etudiant.id_etudiant  = %(id_etudiant)s
            LIMIT 1
        """,
            params={"id_module": params["id_module"], "id_etudiant": user.id},
            allowedRolesRequester="connected_user",  # règle string : pas de récursion
        ),
    )
    return bool(rows)


def is_current_user_module_responsible(user: User | None, params: dict | None) -> bool:
    """L'enseignant connecté est-il responsable de ce module ?"""
    if user is None or user.main_role != "enseignant":
        return False

    id_module = (params or {}).get("id_module")
    if id_module is None:
        return False

    # imports locaux : dependencies -> checker -> rules -> predicates -> dependencies
    from api.dependencies import db_request
    from models.request import SQLRequest

    rows = db_request(
        user,
        SQLRequest(
            request="""
            SELECT 1
            FROM MAQUETTE_module
            WHERE id_module = %(id_module)s
              AND id_responsable = %(id_user)s
            LIMIT 1
        """,
            params={"id_module": id_module, "id_user": user.id},
            allowedRolesRequester="connected_user",  # règle string : pas de récursion
        ),
    )
    return bool(rows)


def internship_responsibility_covers(user: User, program: str, year: str | int) -> bool:
    """Une responsabilité « stage » de l'utilisateur couvre-t-elle cette filière et cette année ?

    Règle partagée par la création de stage et la liste des étudiants affectables : une dimension
    présente dans la responsabilité restreint le périmètre, une dimension absente est un joker.
    """
    from access_control.responsibilities import has_any_of_responsibilities
    from access_control.types import Responsibility

    scope = {"filiere": str(program), "annee": str(year)}
    return has_any_of_responsibilities(user, [Responsibility(type_objet="stage", dimensions=scope)])


def _is_covering_internship_scope(user: User, scope_rows: list[dict]) -> bool:
    """Vrai si le périmètre lu en base (filière, année) est couvert par l'utilisateur."""
    if not scope_rows:
        return False  # étudiant ou stage inconnu : refusé
    return internship_responsibility_covers(user, scope_rows[0]["filiere"], scope_rows[0]["annee"])


def is_current_user_internship_responsible_for_student(
    user: User | None, params: dict | None
) -> bool:
    """L'enseignant connecté a-t-il une responsabilité « stage » qui couvre la filière et l'année
    de la promo réelle de l'étudiant (params["id_etudiant"]) ? Jamais celles du corps de la requête.
    """
    id_student = (params or {}).get("id_etudiant")
    if user is None or user.main_role != "enseignant" or id_student is None:
        return False

    # imports locaux : dependencies -> checker -> rules -> predicates -> dependencies
    from api.dependencies import db_request
    from models.request import SQLRequest

    rows = db_request(
        user,
        SQLRequest(
            request="""
            SELECT LNM_filiere.nom_filiere AS "filiere", LNM_promo.annee AS "annee"
            FROM LNM_etudiant
            JOIN LNM_promo   ON LNM_promo.id_promo     = LNM_etudiant.id_promo
            JOIN LNM_filiere ON LNM_filiere.id_filiere = LNM_promo.id_filiere
            WHERE LNM_etudiant.id_etudiant = %(id_etudiant)s
        """,
            params={"id_etudiant": id_student},
            allowedRolesRequester="connected_user",  # règle string : pas de récursion
        ),
    )
    return _is_covering_internship_scope(user, rows)


def is_current_user_internship_responsible_for_stage(
    user: User | None, params: dict | None
) -> bool:
    """Même règle pour un stage existant (params["id_stage"]) : le périmètre est celui de
    l'étudiant du stage tel qu'il est en base, jamais l'étudiant écrit dans l'adresse.
    """
    id_stage = (params or {}).get("id_stage")
    if user is None or user.main_role != "enseignant" or id_stage is None:
        return False

    from api.dependencies import db_request
    from models.request import SQLRequest

    rows = db_request(
        user,
        SQLRequest(
            request="""
            SELECT f.nom_filiere AS "filiere", p.annee AS "annee"
            FROM LNM_stage s
            JOIN LNM_etudiant e ON e.id_etudiant = s.id_etudiant
            JOIN LNM_promo p    ON p.id_promo    = e.id_promo
            JOIN LNM_filiere f  ON f.id_filiere  = p.id_filiere
            WHERE s.id_stage = %(id_stage)s
        """,
            params={"id_stage": id_stage},
            allowedRolesRequester="connected_user",  # règle string : pas de récursion
        ),
    )
    return _is_covering_internship_scope(user, rows)


def filiere_responsibility_covers(user: User, program: str) -> bool:
    """Une responsabilité « filiere » de l'utilisateur couvre-t-elle cette filière ?

    Une responsabilité sans dimension (ou de type « all ») couvre toutes les filières ; une
    responsabilité restreinte à une année ne couvre pas la filière entière.
    """
    from access_control.responsibilities import has_any_of_responsibilities
    from access_control.types import Responsibility

    required = Responsibility(type_objet="filiere", dimensions={"filiere": str(program)})
    return has_any_of_responsibilities(user, [required])


def is_current_user_filiere_responsible(user: User | None, params: dict | None) -> bool:
    """L'utilisateur a-t-il une responsabilité « filiere » qui couvre la filière demandée
    (params["nom_filiere"]) ?"""
    if user is None:
        return False

    program = (params or {}).get("nom_filiere")
    if not program:
        return False

    return filiere_responsibility_covers(user, program)


def is_current_user_responsible_for_student(user: User | None, params: dict | None) -> bool:
    """L'enseignant connecté est-il responsable du périmètre de l'étudiant
    (responsable de la filière ou de la promo en base, ou responsabilité filière/stage) ?
    """
    id_student = (params or {}).get("id_etudiant")
    if user is None or user.main_role != "enseignant" or id_student is None:
        return False

    # imports locaux : dependencies -> checker -> rules -> predicates -> dependencies
    from access_control.responsibilities import has_any_of_responsibilities
    from access_control.types import Responsibility
    from api.dependencies import db_request
    from models.request import SQLRequest

    rows = db_request(
        user,
        SQLRequest(
            request="""
            SELECT f.nom_filiere AS "filiere",
                   p.annee AS "annee",
                   f.id_responsable AS "id_filiere_responsable",
                   p.id_responsable AS "id_promo_responsable"
            FROM LNM_etudiant e
            JOIN LNM_promo p   ON p.id_promo   = e.id_promo
            JOIN LNM_filiere f ON f.id_filiere = p.id_filiere
            WHERE e.id_etudiant = %(id_etudiant)s
        """,
            params={"id_etudiant": id_student},
            allowedRolesRequester="connected_user",  # règle string : pas de récursion
        ),
    )
    if not rows:
        return False

    row = rows[0]
    if user.id in (row["id_filiere_responsable"], row["id_promo_responsable"]):
        return True

    scope = {"filiere": str(row["filiere"]), "annee": str(row["annee"])}
    return has_any_of_responsibilities(
        user,
        [
            Responsibility(type_objet="filiere", dimensions=scope),
            Responsibility(type_objet="stage", dimensions=scope),
        ],
    )
