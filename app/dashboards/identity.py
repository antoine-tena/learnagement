"""Qui appelle, lu au serveur à chaque requête dans le cookie `lnm_token`.

La page ne reçoit ni le jeton, ni l'identifiant, ni le rôle : un callback les demande ici, et rien
de ce que le navigateur envoie ne les change.
"""

from typing import NamedTuple

from dash import Input

from auth import decode_token, token_from_cookie

# Un compte à plusieurs rôles prend le premier de cette liste.
ROLES_BY_PRIORITY = ("enseignant", "etudiant", "administratif")

# Le bloc de la page qui relance les callbacks une fois la session ouverte. Sa valeur n'est lue
# nulle part : la changer dans le navigateur ne fait que rafraîchir.
SESSION_READY_ID = "session_ready"
SESSION_READY_INPUT = Input(SESSION_READY_ID, "data")


class Identity(NamedTuple):
    """L'utilisateur de la requête en cours, et le jeton qui le prouve à l'API."""

    token: str
    user_id: int
    role: str


def current_token() -> str | None:
    """Le jeton de la requête en cours, à rendre à l'API."""
    return token_from_cookie()


def current_identity() -> Identity:
    """L'identité de la requête en cours.

    Lève jwt.InvalidTokenError sans jeton valide, ValueError sans rôle connu.
    """
    token = token_from_cookie()
    claims = decode_token(token)
    for role in ROLES_BY_PRIORITY:
        if role in claims["roles"]:
            return Identity(token, claims["id"], role)
    raise ValueError("Unknown user class")
