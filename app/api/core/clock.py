"""L'heure du campus : les notions de calendrier (jour, mois, horodatage lu par un humain)."""

from datetime import datetime
from zoneinfo import ZoneInfo

CAMPUS_TIME_ZONE = ZoneInfo("Europe/Paris")
EXPORT_STAMP_FORMAT = "%Y-%m-%d_%H-%M-%S"
SCHOOL_YEAR_START_MONTH = 9


def campus_now() -> datetime:
    """L'instant présent, à l'heure du campus."""
    return datetime.now(CAMPUS_TIME_ZONE)


def current_school_year(moment: datetime | None = None) -> str:
    """L'année scolaire, comme « 2026-2027 » ; elle commence le 1er septembre à Paris."""
    campus_moment = (moment or campus_now()).astimezone(CAMPUS_TIME_ZONE)
    has_started = campus_moment.month >= SCHOOL_YEAR_START_MONTH
    first_year = campus_moment.year if has_started else campus_moment.year - 1
    return f"{first_year}-{first_year + 1}"


def export_filename(label: str, moment: datetime | None = None) -> str:
    """Nom d'un export Excel, horodaté à l'heure du campus."""
    stamp = (moment or campus_now()).astimezone(CAMPUS_TIME_ZONE)
    return f"Export_{label}_{stamp.strftime(EXPORT_STAMP_FORMAT)}.xlsx"
