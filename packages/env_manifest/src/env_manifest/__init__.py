"""Declarative per-container environment variable manifest library."""

from env_manifest.dotenv_io import format_dotenv, parse_dotenv, parse_dotenv_text, write_env_file
from env_manifest.errors import (
    EnvManifestError,
    InvalidVariableError,
    ManifestSchemaError,
    MissingVariableError,
    UnknownContainerError,
)
from env_manifest.manifest import EnvManifest, load_manifest, load_manifest_data
from env_manifest.renderer import (
    DEFAULT_FILENAME_TEMPLATE,
    render_all_containers,
    render_container_env,
    write_container_env_files,
)
from env_manifest.spec import VariableSpec
from env_manifest.validator import validate_value

__all__ = [
    "DEFAULT_FILENAME_TEMPLATE",
    "EnvManifest",
    "EnvManifestError",
    "InvalidVariableError",
    "ManifestSchemaError",
    "MissingVariableError",
    "UnknownContainerError",
    "VariableSpec",
    "format_dotenv",
    "load_manifest",
    "load_manifest_data",
    "parse_dotenv",
    "parse_dotenv_text",
    "render_all_containers",
    "render_container_env",
    "validate_value",
    "write_container_env_files",
    "write_env_file",
]
