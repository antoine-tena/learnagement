"""Manifest model and TOML loader."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from env_manifest.errors import ManifestSchemaError, UnknownContainerError
from env_manifest.spec import VariableSpec, parse_variable_spec

SUPPORTED_MANIFEST_VERSION = 1
ALLOWED_ROOT_KEYS = frozenset({"version", "containers", "variables"})


@dataclass(frozen=True, slots=True)
class EnvManifest:
    """Declarative mapping of environment variables to their target containers."""

    version: int
    containers: tuple[str, ...]
    variables: dict[str, VariableSpec]

    def variables_for(self, container: str) -> tuple[VariableSpec, ...]:
        """Return all variable specs assigned to the given container."""
        if container not in self.containers:
            raise UnknownContainerError(container)
        return tuple(
            spec for spec in self.variables.values() if container in spec.containers
        )

    def secret_names(self) -> frozenset[str]:
        """Return the set of variable names marked as secret."""
        return frozenset(name for name, spec in self.variables.items() if spec.secret)


def _parse_containers(raw: object) -> tuple[str, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, dict):
        raise ManifestSchemaError("'containers' section must be a TOML table.")
    names = raw.get("names")
    if not isinstance(names, list) or not all(isinstance(n, str) and n for n in names):
        raise ManifestSchemaError("'containers.names' must be a list of non-empty strings.")
    if len(set(names)) != len(names):
        raise ManifestSchemaError("'containers.names' contains duplicate entries.")
    return tuple(names)


def _derive_containers(
    declared: tuple[str, ...], variables: dict[str, VariableSpec]
) -> tuple[str, ...]:
    if declared:
        return declared
    seen: list[str] = []
    for spec in variables.values():
        for container in spec.containers:
            if container not in seen:
                seen.append(container)
    return tuple(seen)


def load_manifest_data(data: dict[str, object]) -> EnvManifest:
    """Validate a parsed TOML mapping and build an EnvManifest."""
    unknown_root = set(data) - ALLOWED_ROOT_KEYS
    if unknown_root:
        joined = ", ".join(sorted(unknown_root))
        raise ManifestSchemaError(f"Unknown top-level manifest keys: {joined}.")
    version = data.get("version", SUPPORTED_MANIFEST_VERSION)
    if version != SUPPORTED_MANIFEST_VERSION or isinstance(version, bool):
        raise ManifestSchemaError(
            f"Unsupported manifest version '{version}' (expected {SUPPORTED_MANIFEST_VERSION})."
        )
    declared_containers = _parse_containers(data.get("containers"))
    known = frozenset(declared_containers)
    raw_vars = data.get("variables")
    if not isinstance(raw_vars, dict):
        raise ManifestSchemaError("Manifest must contain a '[variables]' table.")
    variables = {
        name: parse_variable_spec(name, raw_spec, known)
        for name, raw_spec in raw_vars.items()
    }
    containers = _derive_containers(declared_containers, variables)
    return EnvManifest(version=version, containers=containers, variables=variables)


def load_manifest(path: str | Path) -> EnvManifest:
    """Load and validate a TOML environment manifest from disk."""
    manifest_path = Path(path)
    try:
        raw_bytes = manifest_path.read_bytes()
    except OSError as exc:
        raise ManifestSchemaError(f"Cannot read manifest '{manifest_path}': {exc}.") from exc
    try:
        parsed = tomllib.loads(raw_bytes.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError) as exc:
        raise ManifestSchemaError(f"Malformed TOML in '{manifest_path}': {exc}.") from exc
    return load_manifest_data(parsed)
