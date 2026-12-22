"""Ce que `rotate-secrets` laisse sur le disque, et que `doctor` relit. Bibliothèque standard."""

from datetime import UTC, datetime

# Dans `.env` : l'instant (UTC, ISO 8601) du dernier changement des secrets
ROTATED_AT_KEY = "SECRETS_ROTATED_AT"
# Les nouvelles valeurs, écrites avant le premier changement : une rotation coupée net se défait
PENDING_FILE_NAME = ".env.rotation-en-cours"
BACKUP_FILE_PREFIX = ".env.avant-rotation-"
SECRETS_MAX_AGE_DAYS = 365


def now_stamp() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def age_days(rotated_at: str, now: datetime | None = None) -> int | None:
    """Les jours écoulés depuis `rotated_at`, None si la valeur ne se lit pas."""
    try:
        instant = datetime.fromisoformat(rotated_at)
    except ValueError:
        return None
    if instant.tzinfo is None:
        instant = instant.replace(tzinfo=UTC)
    return ((now or datetime.now(UTC)) - instant).days
