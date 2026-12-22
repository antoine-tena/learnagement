"""Une commande dans un conteneur, sans secret dans les arguments d'un processus."""

import os

from launcher.masking import mask
from launcher.rotation.context import RotationContext
from launcher.rotation.errors import RotationError


def exec_in(
    context: RotationContext,
    container: str,
    command: list[str],
    *,
    env: dict[str, str] | None = None,
    stdin: str = "",
) -> str:
    """Les secrets passent par `env` (`-e NOM`, sans la valeur) ou par l'entrée standard."""
    secrets_env = env or {}
    flags = [part for name in secrets_env for part in ("-e", name)]
    completed = context.run(
        [*context.engine, "exec", "-i", *flags, container, *command],
        input=stdin,
        capture_output=True,
        text=True,
        errors="replace",
        env={**os.environ, **secrets_env},
        check=False,
    )
    if completed.returncode != 0:
        known = {*context.old.values(), *context.new.values()}
        secret_values = {value for value in known if len(value) >= 16} | set(secrets_env.values())
        reason = mask(completed.stderr.strip(), secret_values)
        raise RotationError(f"{container} : {reason}")
    return completed.stdout
