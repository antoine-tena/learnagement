"""Exceptions for env_manifest.

Error messages always identify the offending variable name and never include its value.
"""


class EnvManifestError(Exception):
    """Base error for manifest loading, validation, and rendering."""


class ManifestSchemaError(EnvManifestError):
    """Raised when a manifest file violates the declarative schema."""


class UnknownContainerError(EnvManifestError):
    """Raised when rendering an environment for an undeclared container."""

    def __init__(self, container: str) -> None:
        self.container = container
        super().__init__(f"Unknown container '{container}' in manifest.")


class MissingVariableError(EnvManifestError):
    """Raised when a required variable is missing or empty for a container."""

    def __init__(self, variable: str, container: str) -> None:
        self.variable = variable
        self.container = container
        super().__init__(
            f"Missing required environment variable '{variable}' for container '{container}'."
        )


class InvalidVariableError(EnvManifestError):
    """Raised when a variable value fails runtime validation (never echoes the value)."""

    def __init__(self, variable: str, container: str, reason: str) -> None:
        self.variable = variable
        self.container = container
        self.reason = reason
        super().__init__(
            f"Invalid environment variable '{variable}' for container '{container}': {reason}."
        )
