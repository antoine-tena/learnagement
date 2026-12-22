"""Limite de débit des routes publiques, comptée en base pour tous les processus de l'API.

La clé est l'adresse du client réel (`core.client_address`) : un compteur par personne, même
derrière le front PHP. Base injoignable : chaque processus compte en mémoire, avec les mêmes
seuils.
"""

from slowapi import Limiter

from core.client_address import get_client_ip
from repositories.rate_limit_storage import RATE_LIMIT_STORAGE_SCHEME

LOGIN_RATE_LIMIT = "60/minute"
ACTIVATION_RATE_LIMIT = "10/minute"

limiter = Limiter(
    key_func=get_client_ip,
    storage_uri=f"{RATE_LIMIT_STORAGE_SCHEME}://",
    in_memory_fallback_enabled=True,
)
