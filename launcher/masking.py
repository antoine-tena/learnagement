"""Masquer les secrets et les données personnelles d'un texte avant de l'afficher.

Bibliothèque standard seule : le diagnostic (`doctor`) marche sans l'environnement du lanceur.
"""

import re
from collections.abc import Iterable, Mapping

MASK = "***"
# En dessous, une valeur (« true », un port) se confondrait avec le texte ordinaire
SENSITIVE_VALUE_MIN_LENGTH = 6
SENSITIVE_NAME_PATTERN = re.compile(
    r"PASSWORD|PASSWD|SECRET|TOKEN|API_KEY|ACCESS_KEY|_KEY$|_KEY_|DSN|WEBHOOK|ALERT_URL"
    r"|EMAIL_URL|REPOSITORY|^RCLONE_CONFIG"
)
_PATTERNS = (
    (re.compile(r"(\b[a-z][a-z0-9+.-]*://)[^/\s:@]*:[^/\s@]+@", re.I), rf"\1{MASK}@"),
    (re.compile(r"\b(Bearer|Basic)\s+[\w.+/=~-]+", re.I), rf"\1 {MASK}"),
    (re.compile(r"\beyJ[\w-]+\.[\w-]+\.[\w-]+"), MASK),
    (
        re.compile(
            r"((?:password|passwd|pwd|secret|token|api[_-]?key)[\w-]*[\"']?\s*(?:[=:]|by)\s*)"
            r"(\"[^\"]*\"|'[^']*'|[^\s,;&}]+)",
            re.I,
        ),
        rf"\1{MASK}",
    ),
    (re.compile(r"\b[0-9a-fA-F]{32,}\b"), MASK),
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), f"{MASK}@{MASK}"),
    (re.compile(r"\b(?!127\.|0\.0\.0\.0)(?:\d{1,3}\.){3}\d{1,3}\b"), MASK),
)


def sensitive_values(*environments: Mapping[str, str]) -> set[str]:
    """Les valeurs à ne jamais afficher : celles des variables au nom sensible."""
    return {
        value
        for variables in environments
        for name, value in variables.items()
        if SENSITIVE_NAME_PATTERN.search(name) and len(value) >= SENSITIVE_VALUE_MIN_LENGTH
    }


def mask(text: str, values: Iterable[str] = ()) -> str:
    """`text` sans les valeurs connues, puis sans ce qui ressemble à un secret, mail ou IP."""
    for value in sorted(values, key=len, reverse=True):
        if value:
            text = text.replace(value, MASK)
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text
