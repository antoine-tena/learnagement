"""Serveur HTTP de l'assistant APC : /health, /query et /guided."""

import json
import logging
from concurrent.futures import TimeoutError as FuturesTimeoutError
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from learnagement_assistant.config import (
    ASSISTANT_HOST,
    ASSISTANT_MAX_BODY_BYTES,
    ASSISTANT_PORT,
    DEFAULT_CATEGORY,
)
from learnagement_assistant.query_service import GUIDED_QUERIES
from learnagement_assistant.retriever import DEFAULT_TOP_K
from learnagement_assistant.service import (
    UNINDEXED_MESSAGE,
    AssistantWorker,
    BoundedRequestQueue,
    IndexNotReadyError,
    QueryValidationError,
    QueueFullError,
)

logger = logging.getLogger(__name__)


class AssistantHTTPServer(ThreadingHTTPServer):
    """Serveur HTTP threadé portant le worker et la file bornée."""

    def __init__(
        self,
        server_address: tuple[str, int],
        worker: AssistantWorker,
        queue: BoundedRequestQueue,
        max_body_bytes: int = ASSISTANT_MAX_BODY_BYTES,
    ) -> None:
        self.worker = worker
        self.queue = queue
        self.max_body_bytes = max_body_bytes
        super().__init__(server_address, AssistantRequestHandler)


class AssistantRequestHandler(BaseHTTPRequestHandler):
    """Gère les sondes de santé et les requêtes RAG."""

    server: AssistantHTTPServer

    def log_message(self, format: str, *args: object) -> None:
        logger.info("%s - %s", self.address_string(), format % args)

    def _send_json(self, status: HTTPStatus, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json_body(self) -> dict[str, Any]:
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            raise QueryValidationError("En-tête Content-Length requis.")
        try:
            length = int(raw_length)
        except ValueError as exc:
            raise QueryValidationError("Content-Length invalide.") from exc
        if length <= 0 or length > self.server.max_body_bytes:
            raise QueryValidationError(
                f"Taille du corps invalide (max {self.server.max_body_bytes} octets)."
            )
        raw = self.rfile.read(length)
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise QueryValidationError("Corps JSON invalide.") from exc
        if not isinstance(parsed, dict):
            raise QueryValidationError("Le corps JSON doit être un objet.")
        return parsed

    def do_GET(self) -> None:
        if self.path != "/health":
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Route inconnue."})
            return
        self._send_json(
            HTTPStatus.OK,
            {"status": "ok", "index_ready": self.server.worker.is_index_ready()},
        )

    def do_POST(self) -> None:
        if self.path not in ("/query", "/guided"):
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Route inconnue."})
            return
        try:
            payload = self._read_json_body()
            query, formation, category, top_k = _extract_params(self.path, payload)
            result = self.server.queue.submit(
                self.server.worker.search,
                query,
                formation=formation,
                category=category,
                top_k=top_k,
            )
            self._send_json(HTTPStatus.OK, dict(result))
        except QueryValidationError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except QueueFullError as exc:
            self._send_json(HTTPStatus.TOO_MANY_REQUESTS, {"error": str(exc)})
        except FuturesTimeoutError:
            self._send_json(
                HTTPStatus.GATEWAY_TIMEOUT,
                {"error": "Délai d'attente dépassé dans la file de l'assistant."},
            )
        except IndexNotReadyError:
            self._send_json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {"status": "unindexed", "answer": UNINDEXED_MESSAGE, "hits": []},
            )


def _extract_params(path: str, payload: dict[str, Any]) -> tuple[str, str | None, str | None, int]:
    formation = payload.get("formation")
    category = payload.get("category")
    if formation is not None and not isinstance(formation, str):
        raise QueryValidationError("'formation' doit être une chaîne.")
    if category is not None and not isinstance(category, str):
        raise QueryValidationError("'category' doit être une chaîne.")

    raw_top_k = payload.get("top_k", DEFAULT_TOP_K)
    if isinstance(raw_top_k, bool) or not isinstance(raw_top_k, int):
        raise QueryValidationError("'top_k' doit être un entier.")

    if path == "/guided":
        if not formation or not formation.strip():
            raise QueryValidationError("'formation' est requis pour /guided.")
        cat = (category or DEFAULT_CATEGORY).strip().lower()
        template = GUIDED_QUERIES.get(cat, GUIDED_QUERIES[DEFAULT_CATEGORY])
        query = template.format(formation=formation.strip().lower())
        return query, formation, cat, raw_top_k

    raw_query = payload.get("query")
    if not isinstance(raw_query, str):
        raise QueryValidationError("'query' doit être une chaîne.")
    return raw_query, formation, category, raw_top_k


def create_server(
    host: str = ASSISTANT_HOST,
    port: int = ASSISTANT_PORT,
    worker: AssistantWorker | None = None,
    queue: BoundedRequestQueue | None = None,
) -> AssistantHTTPServer:
    return AssistantHTTPServer(
        (host, port),
        worker=worker or AssistantWorker(),
        queue=queue or BoundedRequestQueue(),
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    server = create_server()
    logger.info("Assistant APC démarré sur %s:%s", ASSISTANT_HOST, ASSISTANT_PORT)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        server.queue.shutdown()
