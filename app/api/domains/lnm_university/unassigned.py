"""L'étudiant sans place : l'affectation a été faite et il n'en a reçu aucune."""

from typing import Any

from models.request import AccessRule, SQLRequest
from models.user import User

from ._db import db_request
from .wish_phase import MOBILITY_CAMPAIGN_ROW_ID

# Publiée : un calcul réussi, lancé après la clôture de la saisie en cours. Un calcul d'une
# campagne précédente, ou parti avant les derniers vœux, ne dit rien à l'étudiant.
_UNASSIGNED_QUERY = """
    SELECT e.id_etudiant
    FROM LNM_etudiant e
    JOIN LNM_promo p ON p.id_promo = e.id_promo
    JOIN MOB_campaign c ON c.id_campaign = :id_campaign
    WHERE e.id_etudiant = :id_etudiant
      AND p.annee = 4
      AND EXISTS (
          SELECT 1 FROM MOB_wish w
          WHERE w.id_etudiant = e.id_etudiant AND w.submission_date IS NOT NULL
      )
      AND NOT EXISTS (SELECT 1 FROM MOB_assignment a WHERE a.id_etudiant = e.id_etudiant)
      AND EXISTS (
          SELECT 1 FROM MOB_assignment_run r
          WHERE r.state = 'succeeded' AND r.started_at >= c.wishes_closed_at
      )
"""


def is_unassigned_student(
    current_user: User, rule: AccessRule, owner_params: dict[str, Any]
) -> bool:
    params = {"id_campaign": MOBILITY_CAMPAIGN_ROW_ID, **owner_params}
    request = SQLRequest(request=_UNASSIGNED_QUERY, params=params, allowedRolesRequester=rule)
    return bool(db_request(current_user, request))
