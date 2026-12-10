"""Paquet d'initialisation des vues ExplicitSecondaryKs."""

import dotenv

dotenv.load_dotenv(".env")

from .introspection import (  # noqa: E402
    SchemaInfo,
    leaf_tables,
    link_tables,
    linked_tables,
    tables_with_primary_key_naming_error,
    tables_without_secondary_key,
)
from .views import build_secondary_key_request, init  # noqa: E402

__all__ = [
    "SchemaInfo",
    "build_secondary_key_request",
    "init",
    "leaf_tables",
    "link_tables",
    "linked_tables",
    "tables_with_primary_key_naming_error",
    "tables_without_secondary_key",
]
