from pydantic import BaseModel


# --- Schéma pour le provisionnement CAS ---
class CasUserProvision(BaseModel):
    login:  str
    email:  str
    nom:    str
    prenom: str
    members: list[str] = []
