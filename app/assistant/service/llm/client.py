"""Client LLM unique pour tout ai_service (chatbot, RAG, agent doc).

Il parle le protocole OpenAI (/v1/chat/completions, /v1/embeddings), donc il
fonctionne à l'identique avec Ollama sur le PC ou vLLM/Ollama sur le serveur de
l'école : seul LLM_URL change dans le .env.
"""

import logging
import re

import httpx
from core.config import settings

logger = logging.getLogger(__name__)

# Certains modèles renvoient leur raisonnement entre balises <think> : on le retire
_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)


class LLMError(Exception):
    """Le serveur LLM est injoignable ou a répondu une erreur."""


def _retryable(e: Exception) -> bool:
    """On ne recommence que si le serveur est injoignable ou en erreur interne (5xx)."""
    if isinstance(e, httpx.TransportError):
        return True
    return isinstance(e, httpx.HTTPStatusError) and e.response.status_code >= 500


class LLMClient:
    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        headers = {"Content-Type": "application/json"}
        if settings.LLM_API_KEY:
            headers["Authorization"] = f"Bearer {settings.LLM_API_KEY}"
        self._client = httpx.AsyncClient(
            base_url=settings.LLM_URL,
            headers=headers,
            timeout=settings.LLM_TIMEOUT,
            transport=transport,
        )

    async def _post(self, path: str, body: dict, timeout: float | None) -> dict:
        """POST avec nouvelles tentatives limitées aux erreurs passagères (réseau, 5xx)."""
        last_error: Exception | None = None
        for attempt in range(1, settings.LLM_MAX_RETRIES + 2):
            try:
                resp = await self._client.post(
                    path, json=body, timeout=timeout or settings.LLM_TIMEOUT
                )
                resp.raise_for_status()
                return resp.json()
            except (httpx.TransportError, httpx.HTTPStatusError) as e:
                last_error = e
                # Seulement le type d'erreur : pas d'URL ni de contenu dans les journaux
                logger.warning(
                    "Appel LLM %s échoué (tentative %s) : %s", path, attempt, type(e).__name__
                )
                if not _retryable(e):
                    break
            except ValueError as e:  # corps de réponse qui n'est pas du JSON
                last_error = e
                break
        raise LLMError(f"LLM indisponible : {type(last_error).__name__}")

    async def chat(
        self,
        messages: list[dict],
        temperature: float = 0.2,
        max_tokens: int | None = None,
        json_schema: dict | None = None,
        timeout: float | None = None,
    ) -> str:
        """Envoie une conversation au LLM et renvoie le texte de la réponse.

        Avec json_schema, la sortie est contrainte à ce schéma JSON (response_format) ;
        la validation pydantic reste à faire par l'appelant.
        timeout : délai propre à cet appel (sinon LLM_TIMEOUT).
        """
        body = {
            "model": settings.LLM_MODEL,
            "messages": messages,
            "temperature": temperature,
            "stream": False,
        }
        if max_tokens:
            body["max_tokens"] = max_tokens
        if not settings.LLM_THINK:
            # Ollama : "none" coupe le mode thinking (qwen3.x...), ignoré sinon
            body["reasoning_effort"] = "none"
        if json_schema is not None:
            body["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "output", "schema": json_schema},
            }

        data = await self._post("/chat/completions", body, timeout)
        try:
            content = data["choices"][0]["message"]["content"] or ""
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError(f"Réponse LLM inattendue : {type(e).__name__}") from e
        return _THINK_RE.sub("", content).strip()

    async def embed(self, texts: list[str], timeout: float | None = None) -> list[list[float]]:
        """Renvoie les vecteurs des textes, dans le même ordre (modèle LLM_EMBED_MODEL)."""
        if not texts:
            return []
        data = await self._post(
            "/embeddings", {"model": settings.LLM_EMBED_MODEL, "input": texts}, timeout
        )
        try:
            items = sorted(data["data"], key=lambda d: d["index"])
            vectors = [d["embedding"] for d in items]
        except (KeyError, TypeError) as e:
            raise LLMError(f"Réponse d'embeddings inattendue : {type(e).__name__}") from e
        if len(vectors) != len(texts):
            raise LLMError("Réponse d'embeddings incomplète")
        return vectors

    async def health(self) -> dict:
        """Vérifie que le serveur répond et que le modèle configuré existe."""
        try:
            resp = await self._client.get("/models")
            resp.raise_for_status()
            models = [m["id"] for m in resp.json().get("data", [])]
            return {
                "reachable": True,
                "model": settings.LLM_MODEL,
                "model_available": settings.LLM_MODEL in models,
                "models": models,
            }
        except (httpx.HTTPError, KeyError, ValueError) as e:
            return {"reachable": False, "model": settings.LLM_MODEL, "error": str(e)}

    async def aclose(self) -> None:
        await self._client.aclose()


_llm: LLMClient | None = None


def get_llm() -> LLMClient:
    """Dépendance FastAPI : un seul client partagé par le service."""
    global _llm
    if _llm is None:
        _llm = LLMClient()
    return _llm
