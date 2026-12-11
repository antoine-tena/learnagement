"""Runtime validation of environment variable values.

Validation failures raise InvalidVariableError with a reason and never include the raw value.
"""

import re
from urllib.parse import urlparse

from env_manifest.errors import InvalidVariableError
from env_manifest.spec import VariableSpec

BOOLEAN_VALUES = frozenset({"true", "false", "1", "0", "yes", "no", "on", "off"})
URL_SCHEMES = frozenset({"http", "https"})


def _validate_int(spec: VariableSpec, container: str, value: str) -> None:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise InvalidVariableError(spec.name, container, "expected integer") from exc
    _validate_bounds(spec, container, float(parsed))


def _validate_float(spec: VariableSpec, container: str, value: str) -> None:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise InvalidVariableError(spec.name, container, "expected float") from exc
    _validate_bounds(spec, container, parsed)


def _validate_bounds(spec: VariableSpec, container: str, number: float) -> None:
    if spec.min_value is not None and number < spec.min_value:
        raise InvalidVariableError(spec.name, container, f"value below minimum {spec.min_value}")
    if spec.max_value is not None and number > spec.max_value:
        raise InvalidVariableError(spec.name, container, f"value above maximum {spec.max_value}")


def _validate_bool(spec: VariableSpec, container: str, value: str) -> None:
    if value.strip().lower() not in BOOLEAN_VALUES:
        raise InvalidVariableError(spec.name, container, "expected boolean")


def _validate_url(spec: VariableSpec, container: str, value: str) -> None:
    parsed = urlparse(value)
    if parsed.scheme not in URL_SCHEMES or not parsed.netloc:
        raise InvalidVariableError(spec.name, container, "expected http(s) URL")


def validate_value(spec: VariableSpec, container: str, value: str) -> None:
    """Validate a single variable value against its declarative spec."""
    if value == "":
        return
    if spec.value_type == "int":
        _validate_int(spec, container, value)
    elif spec.value_type == "float":
        _validate_float(spec, container, value)
    elif spec.value_type == "bool":
        _validate_bool(spec, container, value)
    elif spec.value_type == "url":
        _validate_url(spec, container, value)
    if spec.choices and value not in spec.choices:
        allowed = ", ".join(spec.choices)
        raise InvalidVariableError(spec.name, container, f"must be one of: {allowed}")
    if spec.pattern is not None and re.fullmatch(spec.pattern, value) is None:
        raise InvalidVariableError(spec.name, container, "does not match required pattern")
