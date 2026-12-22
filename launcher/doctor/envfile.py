"""Le `.env` : absent, incomplet d'après le manifeste, ou périmé."""

from launcher.config import CONTAINERS
from launcher.doctor.context import DoctorContext
from launcher.doctor.finding import Finding, Level
from launcher.env_propagation import (
    DEFAULT_MANIFEST_PATH,
    EnvManifest,
    load_learnagement_manifest,
)

LAUNCH = "uv run python Learnagement.py"
# Ce que le lanceur lit lui-même, au-delà du manifeste
LAUNCHER_REQUIRED = (
    "INSTANCE_NAME",
    "COMPOSE_PROJECT_NAME",
    "MYSQL_SERVER",
    "MYSQL_DB",
    "MYSQL_USER_LOGIN",
    "MYSQL_USER_PASSWORD",
    "MYSQL_ROOT_PASSWORD",
    "LEARNAGEMENT_ADMINISTRATOR_PASSWORD",
    "JWT_SIGNING_KEY",
)
# Le lanceur les ajoute lui-même à un `.env` qui ne les a pas
ADDED_AT_START = (
    "INTERNAL_PROXY_SECRET",
    "BACKUP_PASSWORD",
    "QDRANT_API_KEY",
    "MYSQL_API_USER_PASSWORD",
    "MYSQL_API_USER_LOGIN",
)


def _manifest(context: DoctorContext) -> EnvManifest:
    path = context.root / "deploy" / DEFAULT_MANIFEST_PATH.name
    return load_learnagement_manifest(path if path.exists() else DEFAULT_MANIFEST_PATH)


def _required_names(context: DoctorContext, manifest: EnvManifest) -> list[str]:
    active = set(CONTAINERS.get(context.env_name, []))
    declared = [
        name
        for name, spec in manifest.variables.items()
        if spec.is_required(context.env_name) and active & set(spec.containers)
    ]
    return sorted(set(declared) | set(LAUNCHER_REQUIRED))


def missing_variables(context: DoctorContext) -> list[str]:
    """Les variables indispensables que le `.env` n'a pas, ou pas encore remplies."""
    values = context.env_file
    return [
        name
        for name in _required_names(context, _manifest(context))
        if values.get(name, "") in ("", name)
    ]


def check_env_present(context: DoctorContext) -> list[Finding]:
    if context.env_path.exists():
        return []
    message = "Pas de fichier .env : cette instance n'a jamais été configurée."
    fix = "python3 bootstrap.py  (pose les questions, puis démarre)"
    return [Finding(Level.WARNING, message, fix)]


def _missing_finding(missing: list[str]) -> list[Finding]:
    added = [name for name in missing if name in ADDED_AT_START]
    lost = [name for name in missing if name not in ADDED_AT_START]
    findings = []
    if lost:
        message = f".env incomplet : il manque {', '.join(lost)}."
        fix = f"Ajouter dans .env : {' '.join(f'{name}=...' for name in lost)}  (modèle : "
        findings.append(Finding(Level.BLOCKING, message, f"{fix}deploy/env.skeleton)"))
    if added:
        message = f".env sans {', '.join(added)} : le lanceur les ajoute au démarrage."
        findings.append(Finding(Level.WARNING, message, f"{LAUNCH} generate-env"))
    return findings


def _invalid_findings(context: DoctorContext) -> list[Finding]:
    manifest = _manifest(context)
    findings = []
    for name, value in context.env_file.items():
        spec = manifest.variables.get(name)
        if spec is None or value in ("", name):
            continue
        reason = _invalid_reason(spec, value)
        if reason:
            message = f".env : la valeur de {name} est invalide ({reason})."
            fix = f"Corriger la ligne {name} du .env (modèle : deploy/env.skeleton)"
            findings.append(Finding(Level.BLOCKING, message, fix))
    return findings


def _invalid_reason(spec: object, value: str) -> str:
    """La raison d'une valeur refusée par le manifeste, jamais la valeur."""
    from env_manifest import InvalidVariableError, validate_value

    try:
        validate_value(spec, spec.containers[0], value)
    except InvalidVariableError as error:
        return error.reason
    return ""


def check_env_complete(context: DoctorContext) -> list[Finding]:
    if not context.env_path.exists():
        return []
    findings = _missing_finding(missing_variables(context)) + _invalid_findings(context)
    return findings or [Finding(Level.OK, ".env complet.")]
