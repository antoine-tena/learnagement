"""Declarative specification for a single environment variable."""

import re
from dataclasses import dataclass

from env_manifest.errors import ManifestSchemaError

VALID_VALUE_TYPES = frozenset({"str", "int", "float", "bool", "url", "enum", "pattern"})
ENV_NAME_PATTERN = re.compile(r"^[A-Z][A-Z0-9_]*$")
ALLOWED_SPEC_KEYS = frozenset(
    {
        "containers",
        "secret",
        "required",
        "required_in",
        "default",
        "type",
        "choices",
        "pattern",
        "min",
        "max",
        "allow_empty",
        "description",
    }
)


@dataclass(frozen=True, slots=True)
class VariableSpec:
    """Validated declarative metadata for one environment variable."""

    name: str
    containers: tuple[str, ...]
    secret: bool = False
    required: bool = False
    required_in: tuple[str, ...] = ()
    default: str | None = None
    value_type: str = "str"
    choices: tuple[str, ...] = ()
    pattern: str | None = None
    min_value: float | None = None
    max_value: float | None = None
    allow_empty: bool = False
    description: str = ""

    def is_required(self, profile: str | None = None) -> bool:
        """Whether this variable must be provided for the given profile."""
        if self.required:
            return True
        return profile is not None and profile in self.required_in


def _expect_str_tuple(raw: object, field: str, var_name: str) -> tuple[str, ...]:
    if not isinstance(raw, list) or not all(isinstance(item, str) and item for item in raw):
        raise ManifestSchemaError(f"Variable '{var_name}': '{field}' must be a list of strings.")
    return tuple(raw)


def _expect_bool(raw: object, field: str, var_name: str) -> bool:
    if not isinstance(raw, bool):
        raise ManifestSchemaError(f"Variable '{var_name}': '{field}' must be a boolean.")
    return raw


def _expect_number(raw: object, field: str, var_name: str) -> float | None:
    if raw is None:
        return None
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ManifestSchemaError(f"Variable '{var_name}': '{field}' must be a number.")
    return float(raw)


def _validate_pattern(raw: object, var_name: str) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ManifestSchemaError(f"Variable '{var_name}': 'pattern' must be a regex string.")
    try:
        re.compile(raw)
    except re.error as exc:
        raise ManifestSchemaError(f"Variable '{var_name}': invalid regex in 'pattern'.") from exc
    return raw


def _validate_spec_consistency(
    var_name: str,
    value_type: str,
    choices: tuple[str, ...],
    pattern: str | None,
    min_value: float | None,
    max_value: float | None,
) -> None:
    if value_type not in VALID_VALUE_TYPES:
        raise ManifestSchemaError(f"Variable '{var_name}': unsupported type '{value_type}'.")
    if value_type == "enum" and not choices:
        raise ManifestSchemaError(f"Variable '{var_name}': type 'enum' requires 'choices'.")
    if value_type == "pattern" and pattern is None:
        raise ManifestSchemaError(f"Variable '{var_name}': type 'pattern' requires 'pattern'.")
    if min_value is not None and max_value is not None and min_value > max_value:
        raise ManifestSchemaError(f"Variable '{var_name}': 'min' cannot exceed 'max'.")


def _parse_default(raw: object, var_name: str) -> str | None:
    if raw is None:
        return None
    if not isinstance(raw, str):
        raise ManifestSchemaError(f"Variable '{var_name}': 'default' must be a string.")
    return raw


def _parse_containers_for_var(
    raw: dict[str, object], var_name: str, known_containers: frozenset[str]
) -> tuple[str, ...]:
    containers = _expect_str_tuple(raw.get("containers"), "containers", var_name)
    if not containers:
        raise ManifestSchemaError(f"Variable '{var_name}': 'containers' must not be empty.")
    if known_containers:
        undeclared = [c for c in containers if c not in known_containers]
        if undeclared:
            raise ManifestSchemaError(
                f"Variable '{var_name}': undeclared containers {', '.join(undeclared)}."
            )
    return containers


def _validate_raw_table(name: str, raw: object) -> dict[str, object]:
    if not ENV_NAME_PATTERN.match(name):
        raise ManifestSchemaError(f"Invalid variable name '{name}'.")
    if not isinstance(raw, dict):
        raise ManifestSchemaError(f"Variable '{name}' must be a TOML table.")
    unknown_keys = set(raw) - ALLOWED_SPEC_KEYS
    if unknown_keys:
        joined = ", ".join(sorted(unknown_keys))
        raise ManifestSchemaError(f"Variable '{name}': unknown fields {joined}.")
    return raw


def parse_variable_spec(
    name: str,
    raw: object,
    known_containers: frozenset[str],
) -> VariableSpec:
    """Validate and construct a VariableSpec from a raw TOML table."""
    table = _validate_raw_table(name, raw)
    containers = _parse_containers_for_var(table, name, known_containers)
    value_type = table.get("type", "str")
    if not isinstance(value_type, str):
        raise ManifestSchemaError(f"Variable '{name}': 'type' must be a string.")
    choices = _expect_str_tuple(table.get("choices", []), "choices", name)
    pattern = _validate_pattern(table.get("pattern"), name)
    min_value = _expect_number(table.get("min"), "min", name)
    max_value = _expect_number(table.get("max"), "max", name)
    _validate_spec_consistency(name, value_type, choices, pattern, min_value, max_value)
    description = table.get("description", "")
    if not isinstance(description, str):
        raise ManifestSchemaError(f"Variable '{name}': 'description' must be a string.")
    return VariableSpec(
        name=name,
        containers=containers,
        secret=_expect_bool(table.get("secret", False), "secret", name),
        required=_expect_bool(table.get("required", False), "required", name),
        required_in=_expect_str_tuple(table.get("required_in", []), "required_in", name),
        default=_parse_default(table.get("default"), name),
        value_type=value_type,
        choices=choices,
        pattern=pattern,
        min_value=min_value,
        max_value=max_value,
        allow_empty=_expect_bool(table.get("allow_empty", False), "allow_empty", name),
        description=description,
    )
