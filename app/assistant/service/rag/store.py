"""Accès à la base vectorielle Qdrant (RAG).

Pour l'instant : vérification de l'état. L'indexation et la recherche
(LlamaIndex + Qdrant) viendront dans ce module (branche feature/ai-rag).
"""

import httpx
from core.config import settings


class VectorStore:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        headers = {"api-key": settings.QDRANT_API_KEY} if settings.QDRANT_API_KEY else {}
        self._client = httpx.AsyncClient(
            base_url=settings.QDRANT_URL, headers=headers, timeout=10, transport=transport
        )

    async def health(self) -> dict:
        """Qdrant répond-il, et la collection des documents existe-t-elle déjà ?"""
        try:
            resp = await self._client.get("/collections")
            resp.raise_for_status()
            names = [c["name"] for c in resp.json()["result"]["collections"]]
            return {
                "reachable": True,
                "collection": settings.RAG_COLLECTION,
                "collection_exists": settings.RAG_COLLECTION in names,
            }
        except (httpx.HTTPError, KeyError, ValueError) as e:
            return {"reachable": False, "collection": settings.RAG_COLLECTION, "error": str(e)}

    async def aclose(self) -> None:
        await self._client.aclose()


_store: VectorStore | None = None


def get_store() -> VectorStore:
    """Dépendance FastAPI : un seul client Qdrant partagé."""
    global _store
    if _store is None:
        _store = VectorStore()
    return _store
