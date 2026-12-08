"""Journalisation commune des tableaux de bord : un format, et pas de bruit de sonde."""

import logging

LOG_FORMAT = "%(asctime)s | %(levelname)s | %(filename)s:%(funcName)s:%(lineno)d | %(message)s"


class HealthFilter(logging.Filter):
    """Écarte les requêtes de la sonde de santé des journaux."""

    def filter(self, record: logging.LogRecord) -> bool:
        return "/health" not in record.getMessage()


logging.getLogger("gunicorn.access").addFilter(HealthFilter())
logging.getLogger().addFilter(HealthFilter())
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)

logger = logging.getLogger(__name__)
