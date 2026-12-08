"""Les URL publiques de l'instance : dev, production en mode local, production en mode domain."""

from pathlib import Path

import pytest

from launcher import env, prod_questions
from launcher.tests.conftest import Generator


def test_dev_urls_carry_the_protocol_and_the_published_port(generate: Generator) -> None:
    urls = generate("dev")
    assert urls["INSTANCE_URL"] == "http://test.invalid:40080"
    assert urls["FRONT_PHP_URL"] == "http://test.invalid:40080"
    assert urls["FRONT_DASH_URL"] == "http://test.invalid:48050"
    assert urls["INSTANCE_PROTOCOL"] == "http"
    assert urls["INSTANCE_HOST"] == "test.invalid"
    assert urls["TRAEFIK_MODE"] == "none"


def test_production_in_local_mode_is_reached_by_port(generate: Generator) -> None:
    urls = generate("prod")
    assert urls["TRAEFIK_MODE"] == "local"
    assert urls["INSTANCE_URL"] == "https://test.invalid:8443"
    assert urls["FRONT_PHP_URL"] == "https://test.invalid:8443"
    assert urls["FRONT_DASH_URL"] == "https://test.invalid:8050"
    assert urls["INSTANCE_PROTOCOL"] == urls["FRONT_PHP_PROTOCOL"] == "https"


def test_production_in_domain_mode_is_reached_by_subdomain(
    generate: Generator, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANSWER_TRAEFIK_MODE", "domain")
    urls = generate("prod")
    assert urls["DOMAIN"] == "learn.example.org"
    assert urls["INSTANCE_URL"] == "https://learn.example.org"
    assert urls["FRONT_PHP_URL"] == "https://www.learn.example.org"
    assert urls["FRONT_DASH_URL"] == "https://dash.learn.example.org"
    assert urls["ACME_EMAIL"] == "ops@learn.example.org"


def test_an_unknown_traefik_mode_is_asked_again(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    answers = iter(["nope", "DOMAIN"])
    monkeypatch.setattr(prod_questions, "ask", lambda *args, **kwargs: next(answers))
    assert prod_questions.ask_traefik_mode() == "domain"
    assert "Invalid mode 'nope'" in capsys.readouterr().out


def test_phpmyadmin_password_is_a_bcrypt_hash_traefik_reads(
    generate: Generator, instance_dir: Path
) -> None:
    line = generate("prod")["PMA_BASICAUTH"]
    user, _, hashed = line.partition(":")
    assert user == "admin"
    assert hashed.startswith("$2y$")
    assert "pma-test-password" not in line
    written = instance_dir / ".env.default"
    env.save_env_file({"PMA_BASICAUTH": line}, written)
    assert written.read_text(encoding="utf-8") == f"PMA_BASICAUTH='{line}'\n"
    assert env.load_env_file(written)["PMA_BASICAUTH"] == line


def test_a_variable_left_at_its_placeholder_is_not_written() -> None:
    kept = env.without_placeholders({"DOMAIN": "DOMAIN", "ENV": "dev", "EMPTY": ""})
    assert kept == {"ENV": "dev", "EMPTY": ""}


@pytest.fixture
def old_env(instance_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = instance_dir / ".env"
    monkeypatch.setattr(env, "ENV_FILE", path)
    return path


def test_an_old_instance_url_gets_its_protocol(old_env: Path) -> None:
    old_env.write_text(
        "ENV=dev\nINSTANCE_URL=machine.example\nFRONT_PHP_PORT=40080\nFRONT_DASH_PORT=48050\n"
        "FRONT_PHP_PROTOCOL=http\n",
        encoding="utf-8",
    )
    env.add_missing_urls()
    fixed = env.load_env_file(old_env)
    assert fixed["INSTANCE_URL"] == "http://machine.example:40080"
    assert fixed["INSTANCE_HOST"] == "machine.example"
    assert fixed["FRONT_DASH_URL"] == "http://machine.example:48050"


def test_a_current_instance_url_is_left_alone(old_env: Path) -> None:
    current = "ENV=dev\nINSTANCE_URL=https://machine.example\n"
    old_env.write_text(current, encoding="utf-8")
    env.add_missing_urls()
    assert old_env.read_text(encoding="utf-8") == current
