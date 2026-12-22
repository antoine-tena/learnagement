"""Clés des compteurs partagés : la base ne garde ni login ni adresse en clair."""

import hashlib
import hmac

from core.security import SECRET_KEY


def counter_key(kind: str, identity: str) -> str:
    """`kind:empreinte`, la même dans tous les processus qui ont la même clé de signature."""
    secret = (SECRET_KEY or "").encode()
    return f"{kind}:{hmac.new(secret, identity.encode(), hashlib.sha256).hexdigest()}"
