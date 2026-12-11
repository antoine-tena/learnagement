"""Tests for TOML manifest loading and schema validation."""

from pathlib import Path

import pytest

from env_manifest import (
    ManifestSchemaError,
    UnknownContainerError,
    load_manifest,
    load_manifest_data,
)

SAMPLE_MANIFEST = """
version = 1

[containers]
names = ["web", "api", "db"]

[variables.APP_ENV]
containers = ["web", "api"]
required = true
default = "dev"
type = "enum"
choices = ["dev", "prod"]

[variables.DB_ROOT_PASSWORD]
containers = ["db"]
secret = true
required = true
"""


def test_load_manifest_from_file(tmp_path: Path) -> None:
    manifest_file = tmp_path / "env.manifest.toml"
    manifest_file.write_text(SAMPLE_MANIFEST, encoding="utf-8")

    manifest = load_manifest(manifest_file)

    assert manifest.version == 1
    assert manifest.containers == ("web", "api", "db")
    assert [spec.name for spec in manifest.variables_for("web")] == ["APP_ENV"]
    assert manifest.secret_names() == frozenset({"DB_ROOT_PASSWORD"})


def test_undeclared_container_in_variable_is_rejected() -> None:
    data = {
        "version": 1,
        "containers": {"names": ["web"]},
        "variables": {"FOO": {"containers": ["worker"]}},
    }
    with pytest.raises(ManifestSchemaError, match="undeclared containers worker"):
        load_manifest_data(data)


def test_unknown_field_in_variable_spec_is_rejected() -> None:
    data = {
        "version": 1,
        "variables": {"FOO": {"containers": ["web"], "bogus": True}},
    }
    with pytest.raises(ManifestSchemaError, match="unknown fields bogus"):
        load_manifest_data(data)


def test_invalid_variable_name_is_rejected() -> None:
    data = {"version": 1, "variables": {"not_upper": {"containers": ["web"]}}}
    with pytest.raises(ManifestSchemaError, match="Invalid variable name"):
        load_manifest_data(data)


def test_enum_without_choices_is_rejected() -> None:
    data = {
        "version": 1,
        "variables": {"MODE": {"containers": ["web"], "type": "enum"}},
    }
    with pytest.raises(ManifestSchemaError, match="requires 'choices'"):
        load_manifest_data(data)


def test_unknown_container_query_raises() -> None:
    manifest = load_manifest_data(
        {"version": 1, "containers": {"names": ["web"]}, "variables": {}}
    )
    with pytest.raises(UnknownContainerError, match="ghost"):
        manifest.variables_for("ghost")


def test_missing_manifest_file_raises_schema_error(tmp_path: Path) -> None:
    with pytest.raises(ManifestSchemaError, match="Cannot read manifest"):
        load_manifest(tmp_path / "missing.toml")
