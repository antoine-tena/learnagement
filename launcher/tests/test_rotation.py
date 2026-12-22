"""T-182 : tous les secrets changent, sans en montrer un, et une panne au milieu se défait."""

import contextlib
import logging
import re
import stat
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import pytest

from launcher import env
from launcher.rotation import RotationError, command, run_rotation
from launcher.rotation.administrator import password_hash
from launcher.rotation.context import RotationContext
from launcher.secrets_state import PENDING_FILE_NAME
from launcher.tests.conftest import Generator
from launcher.tests.rotation_fakes import THIRD_PARTY, FakeServices

CHANGED = (
    "JWT_SIGNING_KEY",
    "INTERNAL_PROXY_SECRET",
    "NEXTAUTH_SECRET",
    "CAS_SERVICE_TOKEN",
    "LEARNAGEMENT_ADMINISTRATOR_PASSWORD",
    "MYSQL_ROOT_PASSWORD",
    "MYSQL_USER_PASSWORD",
    "MYSQL_API_USER_PASSWORD",
    "BACKUP_PASSWORD",
    "QDRANT_API_KEY",
    "GLITCHTIP_SECRET_KEY",
    "GLITCHTIP_DB_PASSWORD",
    "OIDC_CLIENT_SECRET",
    "KEYCLOAK_ADMIN_PASSWORD",
)


@dataclass
class Instance:
    root: Path
    old: dict[str, str]
    original: bytes
    services: FakeServices

    @property
    def values(self) -> dict[str, str]:
        return env.load_env_file(self.root / ".env")


def _simulate_services(services: FakeServices, monkeypatch: pytest.MonkeyPatch) -> None:
    """Les commandes du moteur vont aux services simulés, et rien ne démarre."""
    monkeypatch.setattr(command, "RotationContext", partial(RotationContext, run=services.run))
    monkeypatch.setattr(command, "services_up", lambda context: contextlib.nullcontext())
    monkeypatch.setattr(command, "docker_command", lambda: ["podman"])


@pytest.fixture
def instance(generate: Generator, instance_dir: Path, monkeypatch: pytest.MonkeyPatch) -> Instance:
    """Une instance de production arrêtée, son `.env` écrit, et ses services simulés."""
    variables = env.without_placeholders(generate("prod")) | THIRD_PARTY
    env.save_env_file(variables, env.ENV_FILE)
    env.save_env_file(variables, env.DEFAULT_PART)
    (instance_dir / ".env").chmod(0o640)
    services = FakeServices(variables)
    _simulate_services(services, monkeypatch)
    monkeypatch.setenv("ANSWER_ROTATE_SECRETS", "oui")
    for key in variables:
        monkeypatch.setenv(key, variables[key])
    return Instance(instance_dir, variables, (instance_dir / ".env").read_bytes(), services)


def test_every_secret_changes_in_env_and_in_each_service(instance: Instance) -> None:
    run_rotation()
    values, services = instance.values, instance.services
    assert [key for key in CHANGED if values[key] == instance.old[key]] == []
    assert services.mysql["root"] == values["MYSQL_ROOT_PASSWORD"]
    assert services.mysql["learnagement"] == values["MYSQL_USER_PASSWORD"]
    assert services.mysql["learnagement_api"] == values["MYSQL_API_USER_PASSWORD"]
    assert services.glitchtip == values["GLITCHTIP_DB_PASSWORD"]
    assert services.keycloak_admin == values["KEYCLOAK_ADMIN_PASSWORD"]
    assert services.keycloak_client == values["OIDC_CLIENT_SECRET"]
    assert password_hash.verify(values["LEARNAGEMENT_ADMINISTRATOR_PASSWORD"], services.admin_hash)


def test_old_backup_key_keeps_opening_the_repository(instance: Instance) -> None:
    run_rotation()
    opened = set(instance.services.restic_keys.values())
    assert opened == {instance.old["BACKUP_PASSWORD"], instance.values["BACKUP_PASSWORD"]}


def test_old_env_is_saved_private_and_copies_follow(instance: Instance) -> None:
    run_rotation()
    [backup] = instance.root.glob(".env.avant-rotation-*")
    assert backup.read_bytes() == instance.original
    assert stat.S_IMODE(backup.stat().st_mode) == 0o600
    assert stat.S_IMODE((instance.root / ".env").stat().st_mode) == 0o640
    assert instance.values["SECRETS_ROTATED_AT"].endswith("+00:00")
    assert not (instance.root / PENDING_FILE_NAME).exists()
    assert (instance.root / "deploy" / ".env").read_bytes() == (instance.root / ".env").read_bytes()
    default = env.load_env_file(env.DEFAULT_PART)
    assert default["MYSQL_ROOT_PASSWORD"] == instance.values["MYSQL_ROOT_PASSWORD"]
    # Une nouvelle génération relit les parts : les fichiers de rotation n'en sont pas
    assert env.load_env_parts(instance.root)["ENV"] == "prod"


def test_third_party_secrets_stay_and_are_listed(
    instance: Instance, capsys: pytest.CaptureFixture[str]
) -> None:
    run_rotation()
    assert {key: instance.values[key] for key in THIRD_PARTY} == THIRD_PARTY
    shown = capsys.readouterr().out
    assert "LLM_API_KEY : la faire renouveler" in shown
    assert "GOOGLE_MAPS_API_KEY : https://console.cloud.google.com" in shown
    assert "TOUTES les personnes connectées sont déconnectées" in shown


def test_no_secret_in_output_logs_nor_process_arguments(
    instance: Instance, capsys: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    run_rotation()
    secrets = [values[key] for values in (instance.old, instance.values) for key in CHANGED]
    shown = capsys.readouterr().out + caplog.text
    arguments = " ".join(part for argv in instance.services.argv for part in argv)
    assert [secret for secret in secrets if secret in shown or secret in arguments] == []


@pytest.mark.parametrize(
    "marker",
    [
        "keys add",
        "users/user-id/reset-password",
        "ALTER ROLE",
        "UPDATE LNM_administratif",
        "ALTER USER",
        "keys verify",
    ],
)
def test_a_failure_in_the_middle_brings_back_the_former_state(
    instance: Instance, marker: str, caplog: pytest.LogCaptureFixture
) -> None:
    before = instance.services.state()
    instance.services.failing = [marker]
    with pytest.raises(RotationError) as error:
        run_rotation()
    assert instance.services.state()[:4] == before[:4]
    assert instance.services.restic_keys == {"old-key": instance.old["BACKUP_PASSWORD"]}
    assert (instance.root / ".env").read_bytes() == instance.original
    assert not (instance.root / PENDING_FILE_NAME).exists()
    # La panne simulée répète l'instruction reçue, mot de passe compris : rien n'en ressort
    assert not re.search(r"[0-9a-f]{32}", f"{error.value} {caplog.text}")


def test_a_failure_while_writing_env_reverts_the_database(
    instance: Instance, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls = []

    def propagate_once_broken() -> None:
        calls.append(1)
        if len(calls) == 1:
            raise OSError("disque plein")

    monkeypatch.setattr("launcher.rotation.files.propagate_env", propagate_once_broken)
    before = instance.services.state()
    with pytest.raises(OSError, match="disque plein"):
        run_rotation()
    assert instance.services.state()[:4] == before[:4]
    assert (instance.root / ".env").read_bytes() == instance.original
    assert env.load_env_file(env.DEFAULT_PART)["JWT_SIGNING_KEY"] == instance.old["JWT_SIGNING_KEY"]


def test_an_interrupted_rotation_is_undone_by_the_next_run(
    instance: Instance, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Coupure nette : ni retour ni ménage, comme un `kill -9` après le dernier changement."""

    def cut(steps: list) -> None:
        for step in steps:
            step.apply()
        raise SystemExit(137)

    monkeypatch.setattr(command, "apply_steps", cut)
    monkeypatch.setattr(Path, "unlink", _keep_pending(Path.unlink))
    before = instance.services.state()
    with pytest.raises(SystemExit):
        run_rotation()
    assert instance.services.state() != before
    assert (instance.root / PENDING_FILE_NAME).exists()
    monkeypatch.undo()
    monkeypatch.chdir(instance.root)
    _simulate_services(instance.services, monkeypatch)
    run_rotation()
    assert instance.services.state()[:4] == before[:4]
    assert instance.services.restic_keys == {"old-key": instance.old["BACKUP_PASSWORD"]}
    assert (instance.root / ".env").read_bytes() == instance.original
    assert not (instance.root / PENDING_FILE_NAME).exists()


def _keep_pending(unlink):  # noqa: ANN001, ANN202 : la méthode de Path, enveloppée
    def keep(path: Path, missing_ok: bool = False) -> None:
        if path.name != PENDING_FILE_NAME:
            unlink(path, missing_ok=missing_ok)

    return keep


@pytest.mark.parametrize("answer", ["non", "o", "yes"])
def test_anything_but_oui_changes_nothing(
    instance: Instance, monkeypatch: pytest.MonkeyPatch, answer: str
) -> None:
    monkeypatch.setenv("ANSWER_ROTATE_SECRETS", answer)
    before = instance.services.state()
    run_rotation()
    assert instance.services.state() == before
    assert (instance.root / ".env").read_bytes() == instance.original
    assert list(instance.root.glob(".env.avant-rotation-*")) == []


def test_a_running_instance_is_refused(instance: Instance) -> None:
    instance.services.running = ["learnagement_php_prod", "autre_web_dev"]
    with pytest.raises(RotationError, match=r"L'instance tourne \(learnagement_php_prod\)"):
        run_rotation()
    assert (instance.root / ".env").read_bytes() == instance.original


def test_a_password_that_opens_nothing_stops_before_any_change(instance: Instance) -> None:
    instance.services.mysql["root"] = "changed-by-hand-in-the-database"
    before = instance.services.state()
    with pytest.raises(RotationError, match=r"MYSQL_ROOT_PASSWORD du \.env n'ouvre pas la base"):
        run_rotation()
    assert instance.services.state() == before
    assert list(instance.root.glob(".env.avant-rotation-*")) == []
