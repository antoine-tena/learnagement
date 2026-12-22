"""Keycloak : le mot de passe de son administrateur et le secret du client OpenID Connect."""

import json

from launcher.rotation.catalog import KEYCLOAK_KEY, OIDC_SECRET_KEY
from launcher.rotation.context import RotationContext
from launcher.rotation.errors import RotationError
from launcher.rotation.execute import exec_in
from launcher.rotation.steps import Step

OLD_CLIENT_SECRET_NOTE = "ROTATION_OLD_OIDC_SECRET"
_KCADM = "/opt/keycloak/bin/kcadm.sh"
_CONFIG = "/tmp/learnagement-rotation-kcadm.config"


def _container(context: RotationContext) -> str:
    return f"learnagement_keycloak_{context.instance}"


def _kcadm(context: RotationContext, *arguments: str, stdin: str = "") -> str:
    command = [_KCADM, *arguments, "--config", _CONFIG]
    return exec_in(context, _container(context), command, stdin=stdin)


def _login(context: RotationContext, password: str) -> None:
    port = context.old.get("KEYCLOAK_DOCKER_PORT") or "8080"
    command = [_KCADM, "config", "credentials", "--config", _CONFIG, "--realm", "master"]
    command += ["--server", f"http://localhost:{port}/auth"]
    command += ["--user", context.old.get("KEYCLOAK_ADMIN") or "admin"]
    exec_in(context, _container(context), command, env={"KC_CLI_PASSWORD": password})


def _log_in(context: RotationContext, passwords: list[str]) -> None:
    """Avec l'ancien ou le nouveau mot de passe, selon l'endroit où l'on en est."""
    for password in passwords:
        try:
            _login(context, password)
            return
        except RotationError:
            continue
    raise RotationError(f"{KEYCLOAK_KEY} du .env n'ouvre pas Keycloak : mettez-y l'actuel.")


def _realm(context: RotationContext) -> str:
    return context.old.get("OIDC_REALM") or "learnagement"


def _client_id(context: RotationContext) -> str:
    """L'identifiant interne du client web, vide s'il n'est pas importé."""
    name = context.old.get("OIDC_CLIENT_ID") or "learnagement-web"
    arguments = ("get", "clients", "-r", _realm(context), "-q", f"clientId={name}")
    clients = json.loads(_kcadm(context, *arguments, "--fields", "id"))
    return clients[0]["id"] if clients else ""


def _client_secret(context: RotationContext, client: str) -> str:
    path = f"clients/{client}/client-secret"
    return json.loads(_kcadm(context, "get", path, "-r", _realm(context))).get("value", "")


def _set_client_secret(context: RotationContext, client: str, secret: str) -> None:
    arguments = ("update", f"clients/{client}", "-r", _realm(context), "-f", "-", "--merge")
    _kcadm(context, *arguments, stdin=json.dumps({"secret": secret}))


def _set_admin_password(context: RotationContext, password: str) -> None:
    login = context.old.get("KEYCLOAK_ADMIN") or "admin"
    listing = ("get", "users", "-r", "master", "-q", f"username={login}", "-q", "exact=true")
    user = json.loads(_kcadm(context, *listing, "--fields", "id"))[0]["id"]
    body = {"type": "password", "value": password, "temporary": False}
    arguments = ("update", f"users/{user}/reset-password", "-r", "master", "-f", "-", "-n")
    _kcadm(context, *arguments, stdin=json.dumps(body))


def _set(context: RotationContext, is_new: bool) -> None:
    _log_in(context, context.candidates(KEYCLOAK_KEY))
    client = _client_id(context) if OIDC_SECRET_KEY in context.new else ""
    if client:
        previous = context.notes.get(OLD_CLIENT_SECRET_NOTE) or context.old[OIDC_SECRET_KEY]
        secret = context.new[OIDC_SECRET_KEY] if is_new else previous
        _set_client_secret(context, client, secret)
    if KEYCLOAK_KEY in context.new:
        _set_admin_password(context, context.target(KEYCLOAK_KEY, is_new))
    _forget_session(context)


def _forget_session(context: RotationContext) -> None:
    """Le fichier de kcadm porte un jeton d'administration : il ne reste pas."""
    exec_in(context, _container(context), ["rm", "-f", _CONFIG])


def _check(context: RotationContext) -> None:
    _log_in(context, [context.old[KEYCLOAK_KEY]])
    client = _client_id(context) if OIDC_SECRET_KEY in context.new else ""
    if client:
        context.notes[OLD_CLIENT_SECRET_NOTE] = _client_secret(context, client)
    _forget_session(context)


def _verify(context: RotationContext) -> None:
    _log_in(context, [context.target(KEYCLOAK_KEY, is_new=True)])
    client = _client_id(context) if OIDC_SECRET_KEY in context.new else ""
    if client and _client_secret(context, client) != context.new[OIDC_SECRET_KEY]:
        raise RotationError("Keycloak n'a pas pris le nouveau secret du client.")
    _forget_session(context)


def keycloak_step(context: RotationContext) -> Step:
    return Step(
        "Keycloak (administrateur et client OpenID Connect)",
        apply=lambda: _set(context, is_new=True),
        revert=lambda: _set(context, is_new=False),
        check=lambda: _check(context),
        verify=lambda: _verify(context),
    )
