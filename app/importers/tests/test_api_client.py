"""Tests du client HTTP d'import : aucune connexion SQL directe n'est ouverte."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field

import pytest
from click.testing import CliRunner

from learnagement_scraping import api_client, cli


@dataclass
class FakeTransport:
    status_code: int = 200
    response_body: str = '{"imported": 1}'
    calls: list[tuple[str, dict[str, object], dict[str, str], float]] = field(default_factory=list)

    def __call__(
        self,
        url: str,
        payload: dict[str, object],
        headers: dict[str, str],
        timeout: float,
    ) -> tuple[int, str]:
        self.calls.append((url, payload, headers, timeout))
        return self.status_code, self.response_body


def _client(transport: FakeTransport) -> api_client.ApiClient:
    return api_client.ApiClient(
        base_url="https://api.example.org/",
        token="secret-bearer-token",
        transport=transport,
    )


def test_no_mysql_driver_is_imported() -> None:
    assert "mysql" not in sys.modules
    assert "mysql.connector" not in sys.modules


def test_save_disciplines_posts_json_with_bearer_token() -> None:
    transport = FakeTransport(response_body='{"imported": 2}')
    count = _client(transport).save_disciplines(["L'info", "Maths"])
    assert count == 2
    url, payload, headers, _ = transport.calls[0]
    assert url == "https://api.example.org/import/scraping/disciplines"
    assert payload == {"disciplines": ["L'info", "Maths"]}
    assert headers["Authorization"] == "Bearer secret-bearer-token"


def test_save_semesters_parses_number_from_label() -> None:
    transport = FakeTransport(response_body='{"imported": 1}')
    assert _client(transport).save_semesters(["S5"]) == 1
    url, payload, _, _ = transport.calls[0]
    assert url == "https://api.example.org/import/scraping/semestres"
    assert payload == {"semestres": [{"id_semestre": 5, "semestre": "S5"}]}


def test_semester_without_number_is_refused_before_http_call() -> None:
    transport = FakeTransport()
    with pytest.raises(ValueError, match="sans numéro"):
        _client(transport).save_semesters(["Aucun"])
    assert transport.calls == []


def test_save_teachers_posts_expected_fields() -> None:
    transport = FakeTransport(response_body='{"imported": 1}')
    count = _client(transport).save_teachers([("Alice", "DUPONT", "alice@example.org")])
    assert count == 1
    url, payload, _, _ = transport.calls[0]
    assert url == "https://api.example.org/import/scraping/enseignants"
    assert payload == {
        "enseignants": [{"prenom": "Alice", "nom": "DUPONT", "mail": "alice@example.org"}]
    }


def test_save_module_hours_only_sends_known_fields() -> None:
    transport = FakeTransport(response_body='{"imported": 1}')
    written = _client(transport).save_module_hours(
        "INFO731",
        {"Nb heures TD": "12,5", "Semestre": "S7"},
    )
    assert written == 1
    url, payload, _, _ = transport.calls[0]
    assert url == "https://api.example.org/import/scraping/modules/heures"
    assert payload == {"modules": [{"code_module": "INFO731", "h_td": 12.5}]}


def test_save_modules_hours_batches_modules_and_skips_empty() -> None:
    transport = FakeTransport(response_body='{"imported": 3}')
    written = _client(transport).save_modules_hours(
        {
            "INFO731": {"Nb heures Cours": "10", "Nb heures TD": "12,5"},
            "EMPTY01": {"Semestre": "S7"},
            "INFO732": {"Nb heures TP": "6"},
        }
    )
    assert written == 3
    assert len(transport.calls) == 1
    assert transport.calls[0][1] == {
        "modules": [
            {"code_module": "INFO731", "h_cm": 10.0, "h_td": 12.5},
            {"code_module": "INFO732", "h_tp": 6.0},
        ]
    }


def test_empty_inputs_make_no_http_calls() -> None:
    transport = FakeTransport()
    client = _client(transport)
    assert client.save_disciplines([]) == 0
    assert client.save_semesters([]) == 0
    assert client.save_teachers([]) == 0
    assert client.save_module_hours("INFO731", {"Semestre": "S7"}) == 0
    assert client.save_modules_hours({}) == 0
    assert transport.calls == []


def test_http_error_raises_without_leaking_token() -> None:
    transport = FakeTransport(
        status_code=403,
        response_body=json.dumps({"detail": "Accès refusé"}),
    )
    with pytest.raises(api_client.ApiImportError, match="403") as exc_info:
        _client(transport).save_disciplines(["Info"])
    assert "Accès refusé" in str(exc_info.value)
    assert "secret-bearer-token" not in str(exc_info.value)


def test_from_env_requires_url_and_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(api_client.API_URL_ENV, raising=False)
    monkeypatch.delenv(api_client.API_TOKEN_ENV, raising=False)
    with pytest.raises(api_client.ApiImportError, match=api_client.API_URL_ENV):
        api_client.from_env()

    monkeypatch.setenv(api_client.API_URL_ENV, "https://api.example.org")
    with pytest.raises(api_client.ApiImportError, match=api_client.API_TOKEN_ENV):
        api_client.from_env()

    monkeypatch.setenv(api_client.API_TOKEN_ENV, "tok")
    client = api_client.from_env(transport=FakeTransport())
    assert client.base_url == "https://api.example.org"
    assert client.token == "tok"


def test_cli_disciplines_uses_api_client_without_db(monkeypatch: pytest.MonkeyPatch) -> None:
    transport = FakeTransport(response_body='{"imported": 2}')
    monkeypatch.setattr(cli, "_read_options", lambda _select, *, headless: ["Info", "Maths"])
    monkeypatch.setattr(api_client, "from_env", lambda: _client(transport))
    result = CliRunner().invoke(cli.cli, ["disciplines"])
    assert result.exit_code == 0
    assert "2 disciplines enregistrées." in result.output
    assert len(transport.calls) == 1
    assert "mysql.connector" not in sys.modules
