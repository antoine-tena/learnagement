"""Tests for per-container environment rendering and .env file generation."""

from pathlib import Path

import pytest

from env_manifest import (
    EnvManifest,
    MissingVariableError,
    load_manifest_data,
    parse_dotenv,
    render_container_env,
    write_container_env_files,
)


def _sample_manifest() -> EnvManifest:
    return load_manifest_data(
        {
            "version": 1,
            "containers": {"names": ["web", "api", "db"]},
            "variables": {
                "APP_ENV": {
                    "containers": ["web", "api"],
                    "required": True,
                    "default": "dev",
                    "type": "enum",
                    "choices": ["dev", "prod"],
                },
                "PUBLIC_URL": {
                    "containers": ["web"],
                    "required": True,
                    "type": "url",
                },
                "DB_ROOT_PASSWORD": {
                    "containers": ["db"],
                    "secret": True,
                    "required": True,
                },
                "API_TOKEN": {
                    "containers": ["api"],
                    "secret": True,
                    "required_in": ["prod"],
                },
                "OPTIONAL_FEATURE": {
                    "containers": ["web"],
                    "type": "bool",
                },
            },
        }
    )


def test_web_receives_only_its_declared_variables() -> None:
    manifest = _sample_manifest()
    source = {
        "APP_ENV": "prod",
        "PUBLIC_URL": "https://app.example.org",
        "DB_ROOT_PASSWORD": "ultra-secret-root-pw",
        "API_TOKEN": "ultra-secret-api-token",
        "UNDECLARED_VAR": "should-not-leak",
    }

    web_env = render_container_env(manifest, "web", source, profile="prod")

    assert web_env == {"APP_ENV": "prod", "PUBLIC_URL": "https://app.example.org"}
    assert "DB_ROOT_PASSWORD" not in web_env
    assert "API_TOKEN" not in web_env
    assert "UNDECLARED_VAR" not in web_env


def test_missing_required_variable_names_variable_without_values() -> None:
    manifest = _sample_manifest()
    source = {"DB_ROOT_PASSWORD": "top-secret-password"}

    with pytest.raises(MissingVariableError) as exc_info:
        render_container_env(manifest, "web", source)

    message = str(exc_info.value)
    assert "PUBLIC_URL" in message
    assert "web" in message
    assert "top-secret-password" not in message


def test_profile_specific_requirement() -> None:
    manifest = _sample_manifest()
    source = {"APP_ENV": "dev"}

    assert render_container_env(manifest, "api", source, profile="dev") == {"APP_ENV": "dev"}

    with pytest.raises(MissingVariableError, match="API_TOKEN"):
        render_container_env(manifest, "api", source, profile="prod")


def test_write_container_env_files_and_roundtrip_special_chars(tmp_path: Path) -> None:
    manifest = _sample_manifest()
    source = {
        "APP_ENV": "dev",
        "PUBLIC_URL": "https://app.example.org",
        "DB_ROOT_PASSWORD": "pw$with$dollars",
    }

    written = write_container_env_files(manifest, source, tmp_path)

    assert set(written) == {"web", "api", "db"}
    assert parse_dotenv(written["web"]) == {
        "APP_ENV": "dev",
        "PUBLIC_URL": "https://app.example.org",
    }
    assert parse_dotenv(written["db"]) == {"DB_ROOT_PASSWORD": "pw$with$dollars"}
    assert "'pw$with$dollars'" in written["db"].read_text(encoding="utf-8")
