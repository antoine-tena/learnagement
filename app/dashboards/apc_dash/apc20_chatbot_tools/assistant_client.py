"""Client HTTP vers le service d'assistant documentaire (RAG), avec repli gracieux."""

import logging
import os
from typing import Any

import requests as http

logger = logging.getLogger(__name__)

_DEFAULT_TIMEOUT_SECONDS = 10.0


def rechercher_documents_formation(
    query: str,
    formation: str | None = None,
    category: str | None = None,
    timeout: float = _DEFAULT_TIMEOUT_SECONDS,
) -> str:
    """Interroge le service assistant ; retourne un message lisible même s'il est indisponible."""
    base_url = os.getenv("ASSISTANT_URL", "").strip().rstrip("/")
    if not base_url:
        return "Le service d'assistant documentaire n'est pas configuré (ASSISTANT_URL absent)."

    payload: dict[str, Any] = {"query": query}
    if formation:
        payload["formation"] = formation
    if category:
        payload["category"] = category

    try:
        resp = http.post(f"{base_url}/query", json=payload, timeout=timeout)
    except http.RequestException as exc:
        logger.warning("Assistant documentaire inaccessible : %s", exc)
        return "Le service d'assistant documentaire est temporairement indisponible."

    try:
        data: dict[str, Any] = resp.json()
    except ValueError:
        data = {}

    if resp.status_code == 503:
        return str(
            data.get("answer") or "L'index documentaire des formations n'est pas encore construit."
        )
    if resp.status_code == 429:
        return "Le service d'assistant documentaire est momentanément saturé. Réessayez plus tard."
    if resp.status_code == 400:
        return str(data.get("error") or "Requête invalide pour l'assistant documentaire.")
    if not resp.ok:
        return f"Service d'assistant documentaire indisponible (HTTP {resp.status_code})."

    return str(data.get("answer") or "Aucune information trouvée dans les documents.")
