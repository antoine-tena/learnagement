"""File d'attente bornée et service de recherche de l'assistant APC ([AI-FEATURES])."""

import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal, Protocol, TypedDict

from learnagement_assistant.chunks import SearchHit
from learnagement_assistant.config import (
    ASSISTANT_MAX_CONCURRENCY,
    ASSISTANT_MAX_QUERY_CHARS,
    ASSISTANT_MAX_QUEUE_SIZE,
    ASSISTANT_MAX_TOP_K,
    ASSISTANT_QUEUE_TIMEOUT_SECONDS,
    FAISS_INDEX_FILE,
    FAISS_METADATA_FILE,
)
from learnagement_assistant.generator import SimpleGenerator
from learnagement_assistant.retriever import DEFAULT_TOP_K, Retriever

UNINDEXED_MESSAGE = (
    "Index documentaire non construit : les PDF des formations ne sont pas encore indexés."
)


class IndexNotReadyError(RuntimeError):
    """Levée quand l'index FAISS n'existe pas encore sur disque."""


class QueueFullError(RuntimeError):
    """Levée quand la file d'attente des requêtes est pleine."""


class QueryValidationError(ValueError):
    """Levée quand une requête entrante est invalide ou dépasse les bornes."""


class RetrieverProtocol(Protocol):
    def retrieve(
        self,
        query: str,
        formation: str | None = None,
        category: str | None = None,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[SearchHit]: ...


class AssistantResult(TypedDict):
    status: Literal["ok"]
    answer: str
    hits: list[SearchHit]


class AssistantWorker:
    """Exécute les recherches vectorielles avec chargement paresseux de l'index."""

    def __init__(
        self,
        index_file: Path = FAISS_INDEX_FILE,
        metadata_file: Path = FAISS_METADATA_FILE,
        retriever: RetrieverProtocol | None = None,
        max_query_chars: int = ASSISTANT_MAX_QUERY_CHARS,
        max_top_k: int = ASSISTANT_MAX_TOP_K,
    ) -> None:
        self._index_file = index_file
        self._metadata_file = metadata_file
        self._retriever: RetrieverProtocol | None = retriever
        self._generator = SimpleGenerator()
        self._lock = threading.Lock()
        self.max_query_chars = max_query_chars
        self.max_top_k = max_top_k

    def is_index_ready(self) -> bool:
        if self._retriever is not None:
            return True
        return self._index_file.is_file() and self._metadata_file.is_file()

    def _get_retriever(self) -> RetrieverProtocol:
        with self._lock:
            if self._retriever is not None:
                return self._retriever
            if not (self._index_file.is_file() and self._metadata_file.is_file()):
                raise IndexNotReadyError(UNINDEXED_MESSAGE)
            self._retriever = Retriever()
            return self._retriever

    def search(
        self,
        query: str,
        formation: str | None = None,
        category: str | None = None,
        top_k: int = DEFAULT_TOP_K,
    ) -> AssistantResult:
        cleaned = query.strip()
        if not cleaned:
            raise QueryValidationError("La question ne peut pas être vide.")
        if len(cleaned) > self.max_query_chars:
            raise QueryValidationError(f"La question dépasse {self.max_query_chars} caractères.")
        if top_k < 1 or top_k > self.max_top_k:
            raise QueryValidationError(f"top_k doit être compris entre 1 et {self.max_top_k}.")

        retriever = self._get_retriever()
        norm_formation = formation.strip().lower() if formation and formation.strip() else None
        norm_category = category.strip().lower() if category and category.strip() else None
        hits = retriever.retrieve(
            cleaned, formation=norm_formation, category=norm_category, top_k=top_k
        )
        return {
            "status": "ok",
            "answer": self._generator.generate(hits),
            "hits": hits,
        }


class BoundedRequestQueue:
    """File d'attente et concurrence bornées pour protéger le CPU et la mémoire."""

    def __init__(
        self,
        max_concurrency: int = ASSISTANT_MAX_CONCURRENCY,
        max_queue_size: int = ASSISTANT_MAX_QUEUE_SIZE,
        timeout_seconds: float = ASSISTANT_QUEUE_TIMEOUT_SECONDS,
    ) -> None:
        if max_concurrency < 1:
            raise ValueError("max_concurrency doit être >= 1.")
        if max_queue_size < max_concurrency:
            raise ValueError("max_queue_size doit être >= max_concurrency.")
        self._slots = threading.BoundedSemaphore(max_queue_size)
        self._executor = ThreadPoolExecutor(
            max_workers=max_concurrency, thread_name_prefix="assistant-worker"
        )
        self._timeout_seconds = timeout_seconds

    def submit[T](self, fn: Callable[..., T], *args: object, **kwargs: object) -> T:
        if not self._slots.acquire(blocking=False):
            raise QueueFullError("File d'attente saturée : réessayez plus tard.")
        try:
            future = self._executor.submit(fn, *args, **kwargs)
            return future.result(timeout=self._timeout_seconds)
        finally:
            self._slots.release()

    def shutdown(self) -> None:
        self._executor.shutdown(wait=True)
