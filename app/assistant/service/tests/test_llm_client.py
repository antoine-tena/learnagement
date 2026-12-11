"""Tests du client LLM sans vrai serveur : Ollama est simulé par httpx.MockTransport."""

import json
import os
from collections.abc import Callable

os.environ.setdefault("INSTANCE_SECRET", "test-secret")

import httpx
import pytest
from core.config import settings
from llm.client import LLMClient, LLMError


def make_client(handler: Callable[[httpx.Request], httpx.Response]) -> LLMClient:
    return LLMClient(transport=httpx.MockTransport(handler))


def chat_reply(content: str = "ok") -> httpx.Response:
    return httpx.Response(200, json={"choices": [{"message": {"content": content}}]})


async def test_chat_avec_json_schema_envoie_response_format() -> None:
    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        return chat_reply('{"ok": true}')

    answer = await make_client(handler).chat([{"role": "user", "content": "x"}], json_schema=schema)
    assert answer == '{"ok": true}'
    assert seen["body"]["response_format"] == {
        "type": "json_schema",
        "json_schema": {"name": "output", "schema": schema},
    }


async def test_chat_sans_json_schema_pas_de_response_format() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = json.loads(request.content)
        return chat_reply()

    await make_client(handler).chat([{"role": "user", "content": "x"}])
    assert "response_format" not in seen["body"]


async def test_erreur_500_recommence_puis_llmerror() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(500)

    with pytest.raises(LLMError):
        await make_client(handler).chat([{"role": "user", "content": "x"}])
    assert len(calls) == settings.LLM_MAX_RETRIES + 1


async def test_erreur_400_ne_recommence_pas() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(400, json={"error": "bad request"})

    with pytest.raises(LLMError):
        await make_client(handler).chat([{"role": "user", "content": "x"}])
    assert len(calls) == 1


async def test_reponse_mal_formee_donne_llmerror() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"inattendu": True})

    with pytest.raises(LLMError):
        await make_client(handler).chat([{"role": "user", "content": "x"}])


async def test_embed_renvoie_les_vecteurs_dans_l_ordre() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["body"] = json.loads(request.content)
        # Le serveur renvoie les vecteurs dans le désordre : le client doit les remettre en ordre
        return httpx.Response(
            200,
            json={
                "data": [
                    {"index": 1, "embedding": [0.2]},
                    {"index": 0, "embedding": [0.1]},
                ]
            },
        )

    vectors = await make_client(handler).embed(["a", "b"])
    assert vectors == [[0.1], [0.2]]
    assert seen["path"].endswith("/embeddings")
    assert seen["body"] == {"model": settings.LLM_EMBED_MODEL, "input": ["a", "b"]}


async def test_embed_liste_vide_aucun_appel() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        return httpx.Response(200, json={"data": []})

    assert await make_client(handler).embed([]) == []
    assert calls == []
