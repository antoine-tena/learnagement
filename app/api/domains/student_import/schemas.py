"""Le format JSON standardisé d'un ajout d'étudiants (schema_version 1.0).

    {
      "schema_version": "1.0",
      "id_promo": 3,                      # optionnel : promo par défaut, ou "promo": "IDU FISE 4"
      "etudiants": [
        {"nom": "Dupont", "prenom": "Alice", "mail": "alice@univ.fr"},
        {"nom": "Martin", "prenom": "Bob", "mail": "bob@univ.fr",
         "promo": "SEA FISE 3 Annecy"}     # surcharge la promo par défaut (id_promo ou promo)
      ]
    }

`dry_run` et `skip_existing` sont dans le corps, pas dans l'adresse : les outils du front
(`app_tools.post_endpoint`) n'envoient qu'un corps JSON.
"""

import re
from typing import Any

from pydantic import BaseModel, Field, field_validator

MAX_STUDENTS_PER_IMPORT = 1000
MAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class StudentIn(BaseModel):
    nom: str
    prenom: str
    mail: str
    id_promo: int | None = None
    promo: str | None = None  # nom explicite de la promo (ExplicitSecondaryK)

    @field_validator("nom", "prenom", "mail", "promo", mode="before")
    @classmethod
    def strip_text(cls, value: Any) -> Any:  # noqa: ANN401 (valeur brute avant validation)
        if isinstance(value, str):
            return value.strip() or None  # "" devient None (refusé pour les champs obligatoires)
        return value

    @field_validator("mail")
    @classmethod
    def check_mail(cls, value: str) -> str:
        value = value.lower()
        if not MAIL_PATTERN.match(value):
            raise ValueError("adresse mail invalide")
        return value


class StudentsImportPayload(BaseModel):
    schema_version: str = "1.0"
    id_promo: int | None = None
    promo: str | None = None
    dry_run: bool = False  # valide sans écrire
    skip_existing: bool = False  # ignore les étudiants déjà en base (sinon : erreur)
    etudiants: list[StudentIn] = Field(min_length=1, max_length=MAX_STUDENTS_PER_IMPORT)
