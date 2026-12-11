"""Tests du serveur HTTP et de la file d'attente bornée de l'assistant."""

import json
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from learnagement_assistant.chunks import SearchHit
from learnagement_assistant.retriever import DEFAULT_TOP_K
from learnagement_assistant.server import AssistantHTTPServer, create_server
from learnagement_assistant.service import AssistantWorker, BoundedRequestQueue


class _FakeRetriever:
    def __init__(self, delay_seconds: float = 0.0) -> None:
        self.delay_seconds = delay_seconds
        self.calls: list[tuple[str, str | None, str | None, int]] = []
        self.active = 0
        self.max_active = 0
        self._lock = threading.Lock()

    def retrieve(
        self,
        query: str,
        formation: str | None = None,
        category: str | None = None,
        top_k: int = DEFAULT_TOP_K,
    ) -> list[SearchHit]:
        with self._lock:
            self.active += 1
            self.max_active = max(self.max_active, self.active)
            self.calls.append((query, formation, category, top_k))
        try:
            if self.delay_seconds > 0:
                time.sleep(self.delay_seconds)
            return [
                {
                    "score": 0.91,
                    "chunk": {
                        "chunk_id": "c1",
                        "formation": formation or "idu",
                        "source": "guide.pdf",
                        "file_name": "metiers.pdf",
                        "page": 2,
                        "text": "Ingénieur données et IA.",
                        "category": category or "metiers",
                    },
                }
            ]
        finally:
            with self._lock:
                self.active -= 1


@contextmanager
def _running_server(
    worker: AssistantWorker, queue: BoundedRequestQueue
) -> Iterator[AssistantHTTPServer]:
    server = create_server(host="127.0.0.1", port=0, worker=worker, queue=queue)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        server.server_close()
        queue.shutdown()
        thread.join(timeout=2)


def _request(
    server: AssistantHTTPServer,
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    url = f"http://127.0.0.1:{server.server_port}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def test_health_and_unindexed_query_degrade_gracefully(tmp_path: Path) -> None:
    worker = AssistantWorker(
        index_file=tmp_path / "missing.bin",
        metadata_file=tmp_path / "missing.json",
    )
    queue = BoundedRequestQueue(max_concurrency=1, max_queue_size=2, timeout_seconds=2.0)
    with _running_server(worker, queue) as server:
        status, health = _request(server, "GET", "/health")
        assert status == 200
        assert health == {"status": "ok", "index_ready": False}

        q_status, body = _request(server, "POST", "/query", {"query": "débouchés IDU"})
        assert q_status == 503
        assert body["status"] == "unindexed"
        assert body["hits"] == []


def test_query_and_guided_return_hits_when_indexed(tmp_path: Path) -> None:
    retriever = _FakeRetriever()
    worker = AssistantWorker(
        index_file=tmp_path / "unused.bin",
        metadata_file=tmp_path / "unused.json",
        retriever=retriever,
    )
    queue = BoundedRequestQueue(max_concurrency=1, max_queue_size=4, timeout_seconds=2.0)
    with _running_server(worker, queue) as server:
        status, health = _request(server, "GET", "/health")
        assert status == 200
        assert health == {"status": "ok", "index_ready": True}

        q_status, q_body = _request(
            server,
            "POST",
            "/query",
            {"query": "débouchés", "formation": "IDU", "category": "metiers", "top_k": 3},
        )
        assert q_status == 200
        assert q_body["status"] == "ok"
        assert "metiers.pdf" in q_body["answer"]
        assert len(q_body["hits"]) == 1

        g_status, g_body = _request(
            server, "POST", "/guided", {"formation": "IDU", "category": "metiers"}
        )
        assert g_status == 200
        assert g_body["status"] == "ok"
        assert retriever.calls[-1][1:] == ("idu", "metiers", DEFAULT_TOP_K)


@pytest.mark.parametrize(
    "payload",
    [
        {"query": "   "},
        {"query": "x" * 20},
        {"query": "ok", "top_k": 0},
        {"query": "ok", "top_k": 99},
    ],
)
def test_query_validates_bounds(tmp_path: Path, payload: dict[str, Any]) -> None:
    worker = AssistantWorker(
        index_file=tmp_path / "unused.bin",
        metadata_file=tmp_path / "unused.json",
        retriever=_FakeRetriever(),
        max_query_chars=10,
        max_top_k=5,
    )
    queue = BoundedRequestQueue(max_concurrency=1, max_queue_size=2, timeout_seconds=2.0)
    with _running_server(worker, queue) as server:
        status, _ = _request(server, "POST", "/query", payload)
        assert status == 400


def test_bounded_queue_rejects_overflow_and_limits_concurrency(tmp_path: Path) -> None:
    retriever = _FakeRetriever(delay_seconds=0.2)
    worker = AssistantWorker(
        index_file=tmp_path / "unused.bin",
        metadata_file=tmp_path / "unused.json",
        retriever=retriever,
    )
    queue = BoundedRequestQueue(max_concurrency=1, max_queue_size=1, timeout_seconds=2.0)
    results: list[int] = []

    with _running_server(worker, queue) as server:
        t1 = threading.Thread(
            target=lambda: results.append(_request(server, "POST", "/query", {"query": "un"})[0])
        )
        t1.start()
        time.sleep(0.05)
        status2, _ = _request(server, "POST", "/query", {"query": "deux"})
        t1.join(timeout=2)

        assert results == [200]
        assert status2 == 429
        assert retriever.max_active == 1
