"""La carte des stages : combien de stages par ville et par promo, sans aucun étudiant.

Les coordonnées sont celles du centre de la ville (`LNM_city`), jamais d'une adresse, et aucun
service extérieur n'est appelé : un stage dont la ville n'y figure pas est rendu sans coordonnées.
"""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from access_control.predicates import internship_responsibility_covers
from api.dependencies import Rows, db_request, get_current_active_user
from models.request import SQLRequest
from models.user import User

router = APIRouter()

# Ces rôles voient déjà tous les stages dans la liste ; les autres, leurs responsabilités « stage ».
EVERY_PROGRAM_ROLES = ["responsable_etudes", "responsable_stages"]
ANY_INTERNSHIP_RESPONSIBILITY = {"type_objet": "stage", "filiere": "any", "annee": "any"}

# Le formulaire propose « France » : un pays laissé vide est celui-là.
INTERNSHIP_LOCATIONS_SQL = """
    WITH located AS (
        SELECT TRIM(s.ville) AS city,
               COALESCE(NULLIF(TRIM(s.pays), ''), 'France') AS country,
               s.id_etudiant
        FROM LNM_stage s
    )
    SELECT COALESCE(MIN(c.name), MIN(l.city)) AS "city",
           COALESCE(MIN(c.country), MIN(l.country)) AS "country",
           f.nom_filiere AS "program", p.annee AS "year",
           c.latitude AS "latitude", c.longitude AS "longitude",
           COUNT(*) AS "internship_count"
    FROM located l
    JOIN LNM_etudiant e     ON e.id_etudiant = l.id_etudiant
    JOIN LNM_promo p        ON p.id_promo    = e.id_promo
    LEFT JOIN LNM_filiere f ON f.id_filiere  = p.id_filiere
    LEFT JOIN LNM_city c    ON LOWER(c.name) = LOWER(l.city)
                           AND LOWER(c.country) = LOWER(l.country)
    GROUP BY LOWER(l.country), LOWER(l.city), f.nom_filiere, p.annee, c.latitude, c.longitude
    ORDER BY LOWER(l.country), LOWER(l.city), f.nom_filiere, p.annee
"""


class InternshipLocation(BaseModel):
    """Les stages d'une promo dans une ville ; sans coordonnées si la ville est inconnue."""

    city: str
    country: str
    program: str | None
    year: int | None
    latitude: float | None
    longitude: float | None
    internship_count: int


@router.get(
    "/etudiants/stages/locations",
    tags=["administratif", "enseignant", "internship"],
    summary="Nombre de stages par ville et par promo",
    description="Sans étudiant ni adresse. Responsables des études et des stages : toutes les "
    "filières. Enseignant : celles que couvre une de ses responsabilités « stage ».",
    response_model=list[InternshipLocation],
)
def get_internship_locations(
    current_user: Annotated[User, Depends(get_current_active_user)],
) -> Rows:
    request = SQLRequest(
        request=INTERNSHIP_LOCATIONS_SQL,
        allowedRolesRequester={
            "roles": EVERY_PROGRAM_ROLES,
            "any": [ANY_INTERNSHIP_RESPONSIBILITY],
        },
    )
    rows = db_request(current_user, request)
    if set(EVERY_PROGRAM_ROLES) & set(current_user.roles):
        return rows
    return [
        row
        for row in rows
        if internship_responsibility_covers(current_user, row["program"], row["year"])
    ]
