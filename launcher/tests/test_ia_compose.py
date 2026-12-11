"""Les conteneurs du service IA (ai_service, Ollama, Qdrant) restent dans l'environnement `ia`."""

from pathlib import Path

import pytest
import yaml

from launcher import compose, env
from launcher.config import CONTAINERS
from launcher.tests.conftest import Generator, compose_variables

IA_CONTAINERS = ("ai_service", "ollama", "ollama_init", "qdrant")
IA_VOLUMES = ("learnagement_ollama_models_test", "learnagement_qdrant_data_test")
VARIABLES = compose_variables()
PROD_VARIABLES = compose_variables(ENV="prod", INSTANCE_PROTOCOL="https")


@pytest.mark.parametrize("env_name", ["dev", "monitoring", "prod"])
def test_non_ia_environments_never_launch_ai_containers(env_name: str) -> None:
    """Ni dev, ni monitoring, ni prod ne lancent le service IA, Ollama ou Qdrant."""
    assert not set(IA_CONTAINERS) & set(CONTAINERS[env_name])
    variables = PROD_VARIABLES if env_name == "prod" else VARIABLES
    rendered = yaml.safe_load(compose.render_compose(CONTAINERS[env_name], variables))
    services = rendered["services"]
    volumes = rendered["volumes"]
    for name in IA_CONTAINERS:
        assert f"{name}_test" not in services
    for volume in IA_VOLUMES:
        assert volume not in volumes


def test_ia_environment_includes_ai_containers_and_binds_localhost_only() -> None:
    """L'environnement `ia` inclut les 4 services, sans aucun port exposé hors de la machine."""
    rendered = yaml.safe_load(compose.render_compose(CONTAINERS["ia"], VARIABLES))
    services = rendered["services"]
    volumes = rendered["volumes"]

    for name in IA_CONTAINERS:
        assert f"{name}_test" in services
    for volume in IA_VOLUMES:
        assert volume in volumes

    assert "ports" not in services["ollama_test"]
    assert "ports" not in services["ollama_init_test"]
    assert "ports" not in services["qdrant_test"]
    ai_ports = services["ai_service_test"]["ports"]
    assert len(ai_ports) == 1
    assert ai_ports[0].startswith("127.0.0.1:")


def test_ollama_gpu_reservation_is_optional() -> None:
    """La réservation GPU NVIDIA n'apparaît que lorsque OLLAMA_GPU=true."""
    cpu_services = yaml.safe_load(compose.render_compose(CONTAINERS["ia"], VARIABLES))["services"]
    assert "reservations" not in cpu_services["ollama_test"]["deploy"]["resources"]

    gpu_vars = VARIABLES | {"OLLAMA_GPU": "true"}
    gpu_services = yaml.safe_load(compose.render_compose(CONTAINERS["ia"], gpu_vars))["services"]
    devices = gpu_services["ollama_test"]["deploy"]["resources"]["reservations"]["devices"]
    assert devices[0]["driver"] == "nvidia"
    assert devices[0]["capabilities"] == ["gpu"]


def test_qdrant_api_key_and_urls_are_generated(generate: Generator) -> None:
    """QDRANT_API_KEY est générée et les URLs internes pointent vers l'instance."""
    generated = generate("ia")
    assert len(generated["QDRANT_API_KEY"]) >= 32
    assert generated["QDRANT_API_KEY"] != "QDRANT_API_KEY"
    assert generated["QDRANT_URL"] == "http://qdrant_ia:6333"
    assert generated["LLM_URL"] == "http://ollama_ia:11434/v1"


def test_add_missing_qdrant_api_key_completes_old_env(
    instance_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Une ancienne instance sans QDRANT_API_KEY reçoit une clé générée au chargement."""
    monkeypatch.setattr(env.dotenv, "load_dotenv", lambda *args, **kwargs: True)
    env_file = instance_dir / ".env"
    env_file.write_text("ENV=ia\nINSTANCE_NAME=ia\n", encoding="utf-8")
    env.add_missing_qdrant_api_key()
    loaded = env.load_env_file(env_file)
    assert len(loaded["QDRANT_API_KEY"]) >= 32
