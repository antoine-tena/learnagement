"""Le secret INTERNAL_PROXY_SECRET du front PHP et de l'API, produit par le lanceur."""

from pathlib import Path

import pytest

from launcher import env


def test_a_new_instance_gets_a_random_proxy_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """La valeur du squelette est publique : elle ne doit jamais rester dans une instance."""
    monkeypatch.setattr(env, "ask", lambda *args, **kwargs: "test")
    monkeypatch.setattr(env, "get_local_ip_and_hostname", lambda: ("192.0.2.1", "test.invalid"))
    first = env.generate_base_env()["INTERNAL_PROXY_SECRET"]
    second = env.generate_base_env()["INTERNAL_PROXY_SECRET"]
    assert len(bytes.fromhex(first)) == 32
    assert first != second


@pytest.fixture
def env_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / ".env"
    monkeypatch.setattr(env, "ENV_FILE", path)
    return path


@pytest.mark.parametrize(
    "before",
    [
        "# gardé\nINSTANCE_NAME=test",
        "INTERNAL_PROXY_SECRET=\n",
        "INTERNAL_PROXY_SECRET=INTERNAL_PROXY_SECRET\n",
    ],
)
def test_an_existing_instance_gets_the_missing_secret(env_file: Path, before: str) -> None:
    env_file.write_text(before, encoding="utf-8")
    env.add_missing_proxy_secret()
    after = env_file.read_text(encoding="utf-8")
    assert after.startswith(before)
    assert len(bytes.fromhex(env.load_env_file(env_file)["INTERNAL_PROXY_SECRET"])) == 32


def test_an_existing_secret_is_kept(env_file: Path) -> None:
    env_file.write_text("INTERNAL_PROXY_SECRET=deja-la\n", encoding="utf-8")
    env.add_missing_proxy_secret()
    assert env_file.read_text(encoding="utf-8") == "INTERNAL_PROXY_SECRET=deja-la\n"


def test_loading_the_environment_completes_it_before_copying(
    env_file: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    env_file.write_text("INSTANCE_NAME=test\n", encoding="utf-8")
    copied: list[str] = []
    monkeypatch.setattr(env, "propagate_env", lambda: copied.append(env_file.read_text("utf-8")))
    monkeypatch.setattr(env.dotenv, "load_dotenv", lambda *args: None)
    env.load_env()
    assert "INTERNAL_PROXY_SECRET=" in copied[0]
