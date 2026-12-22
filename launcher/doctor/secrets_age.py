"""L'âge des secrets, et une rotation restée à moitié faite."""

from launcher.doctor.context import DoctorContext
from launcher.doctor.envfile import LAUNCH
from launcher.doctor.finding import Finding, Level
from launcher.secrets_state import (
    PENDING_FILE_NAME,
    ROTATED_AT_KEY,
    SECRETS_MAX_AGE_DAYS,
    age_days,
)

ROTATE = f"{LAUNCH} rotate-secrets"


def check_interrupted_rotation(context: DoctorContext) -> list[Finding]:
    if not (context.root / PENDING_FILE_NAME).exists():
        return []
    message = "Un changement de secrets a été interrompu : la base et .env peuvent diverger."
    return [Finding(Level.BLOCKING, message, f"{ROTATE}  (revient d'abord à l'état d'avant)")]


def check_secrets_age(context: DoctorContext) -> list[Finding]:
    if not context.env_path.exists():
        return []
    age = age_days(context.env_file.get(ROTATED_AT_KEY, ""))
    if age is None:
        return [Finding(Level.OK, "Âge des secrets inconnu (jamais changés par rotate-secrets).")]
    if age > SECRETS_MAX_AGE_DAYS:
        message = f"Les secrets ont {age} jours (conseillé : {SECRETS_MAX_AGE_DAYS} au plus)."
        return [Finding(Level.WARNING, message, ROTATE)]
    return [Finding(Level.OK, f"Les secrets ont {age} jours.")]
