"""Tests for runtime validation of environment variable values."""

import pytest

from env_manifest import InvalidVariableError, VariableSpec, validate_value


def _spec(**kwargs: object) -> VariableSpec:
    return VariableSpec(name="TEST_VAR", containers=("api",), **kwargs)  # type: ignore[arg-type]


def test_int_validation_and_bounds() -> None:
    spec = _spec(value_type="int", min_value=1, max_value=100)
    validate_value(spec, "api", "42")

    with pytest.raises(InvalidVariableError, match="TEST_VAR") as exc_info:
        validate_value(spec, "api", "not-a-number-secret-999")
    assert "not-a-number-secret-999" not in str(exc_info.value)

    with pytest.raises(InvalidVariableError, match="below minimum"):
        validate_value(spec, "api", "0")

    with pytest.raises(InvalidVariableError, match="above maximum"):
        validate_value(spec, "api", "101")


def test_float_validation() -> None:
    spec = _spec(value_type="float", min_value=0.0, max_value=1.0)
    validate_value(spec, "api", "0.25")
    with pytest.raises(InvalidVariableError, match="expected float"):
        validate_value(spec, "api", "abc")


def test_bool_validation() -> None:
    spec = _spec(value_type="bool")
    for valid in ("true", "false", "1", "0", "yes", "no", "TRUE"):
        validate_value(spec, "api", valid)
    with pytest.raises(InvalidVariableError, match="expected boolean"):
        validate_value(spec, "api", "maybe")


def test_url_validation() -> None:
    spec = _spec(value_type="url")
    validate_value(spec, "api", "https://example.org:8443/path")
    with pytest.raises(InvalidVariableError, match="expected http\\(s\\) URL") as exc_info:
        validate_value(spec, "api", "ftp://secret-host/token")
    assert "secret-host" not in str(exc_info.value)


def test_enum_and_pattern_validation_never_leak_values() -> None:
    enum_spec = _spec(value_type="enum", choices=("dev", "prod"))
    validate_value(enum_spec, "api", "prod")
    with pytest.raises(InvalidVariableError, match="TEST_VAR") as exc_info:
        validate_value(enum_spec, "api", "super-secret-env")
    assert "super-secret-env" not in str(exc_info.value)

    pattern_spec = _spec(value_type="pattern", pattern=r"^\d{2}:\d{2}$")
    validate_value(pattern_spec, "api", "02:30")
    with pytest.raises(InvalidVariableError, match="pattern") as exc_info:
        validate_value(pattern_spec, "api", "bad-secret-time")
    assert "bad-secret-time" not in str(exc_info.value)
