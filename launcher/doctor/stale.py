"""Un `.env` périmé : d'avant des variables ajoutées, ou des copies plus anciennes que lui."""

from launcher.config import COMPOSE_DIR
from launcher.doctor.context import DoctorContext
from launcher.doctor.envfile import ADDED_AT_START, LAUNCH, LAUNCHER_REQUIRED
from launcher.doctor.finding import Finding, Level
from launcher.secrets_state import ROTATED_AT_KEY

# Remplies avec le nom de l'instance à la génération : la ligne du modèle ne se recopie pas
_PLACEHOLDER = "INSTANCE_NAME"


def outdated_variables(context: DoctorContext) -> list[str]:
    """Les variables des modèles, avec une valeur par défaut, que le `.env` n'a pas."""
    values = context.env_file
    known = {*ADDED_AT_START, *LAUNCHER_REQUIRED, ROTATED_AT_KEY}
    return sorted(
        name
        for name, default in context.templates().items()
        if name not in values and name not in known and _PLACEHOLDER not in default
    )


def _copy_command(context: DoctorContext, names: list[str]) -> str:
    pattern = f"^({'|'.join(names)})="
    if context.platform == "win32":
        return (
            f"Select-String -Path deploy/env.skeleton -Pattern '{pattern}' | "
            "ForEach-Object Line | Add-Content .env"
        )
    return f"grep -E '{pattern}' deploy/env.skeleton >> .env"


def check_env_outdated(context: DoctorContext) -> list[Finding]:
    if not context.env_path.exists():
        return []
    names = outdated_variables(context)
    if not names:
        return []
    message = f".env périmé : il date d'avant les variables {', '.join(names)}."
    return [Finding(Level.WARNING, message, _copy_command(context, names))]


def check_env_copies(context: DoctorContext) -> list[Finding]:
    copy = context.root / COMPOSE_DIR / ".env"
    if not context.env_path.exists() or not copy.exists():
        return []
    if copy.read_bytes() == context.env_path.read_bytes():
        return []
    message = f"{COMPOSE_DIR}/.env est plus ancien que .env : les conteneurs liraient l'ancien."
    return [Finding(Level.WARNING, message, f"{LAUNCH} generate-env")]
