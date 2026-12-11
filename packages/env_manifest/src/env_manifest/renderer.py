"""Per-container environment rendering and file emission."""

from collections.abc import Iterable, Mapping
from pathlib import Path

from env_manifest.dotenv_io import write_env_file
from env_manifest.errors import MissingVariableError
from env_manifest.manifest import EnvManifest
from env_manifest.spec import VariableSpec
from env_manifest.validator import validate_value

DEFAULT_FILENAME_TEMPLATE = ".env.{container}"


def _resolve_value(
    spec: VariableSpec,
    container: str,
    source: Mapping[str, str],
    profile: str | None,
) -> tuple[bool, str]:
    """Return (should_emit, value) for one variable spec."""
    present = spec.name in source
    raw_value = source.get(spec.name)
    if not present or raw_value is None:
        if spec.default is not None:
            return True, spec.default
        if spec.is_required(profile):
            raise MissingVariableError(spec.name, container)
        return False, ""
    if raw_value == "" and spec.is_required(profile) and not spec.allow_empty:
        raise MissingVariableError(spec.name, container)
    return True, raw_value


def render_container_env(
    manifest: EnvManifest,
    container: str,
    source: Mapping[str, str],
    *,
    profile: str | None = None,
) -> dict[str, str]:
    """Build and validate the minimal environment dictionary for one container."""
    rendered: dict[str, str] = {}
    for spec in manifest.variables_for(container):
        should_emit, value = _resolve_value(spec, container, source, profile)
        if not should_emit:
            continue
        validate_value(spec, container, value)
        rendered[spec.name] = value
    return rendered


def render_all_containers(
    manifest: EnvManifest,
    source: Mapping[str, str],
    *,
    containers: Iterable[str] | None = None,
    profile: str | None = None,
) -> dict[str, dict[str, str]]:
    """Build and validate minimal environments for the selected (or all) containers."""
    target_containers = manifest.containers if containers is None else tuple(containers)
    return {
        container: render_container_env(manifest, container, source, profile=profile)
        for container in target_containers
    }


def write_container_env_files(
    manifest: EnvManifest,
    source: Mapping[str, str],
    output_dir: str | Path,
    *,
    containers: Iterable[str] | None = None,
    profile: str | None = None,
    filename_template: str = DEFAULT_FILENAME_TEMPLATE,
) -> dict[str, Path]:
    """Render and write one minimal .env file per container into output_dir."""
    base_dir = Path(output_dir)
    rendered = render_all_containers(
        manifest, source, containers=containers, profile=profile
    )
    return {
        container: write_env_file(
            env_vars, base_dir / filename_template.format(container=container)
        )
        for container, env_vars in rendered.items()
    }
