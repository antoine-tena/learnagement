"""Lecture de la structure de la base via l'Inspector SQLAlchemy, indépendante du SGBD."""

from typing import Any

from sqlalchemy import Engine, inspect

SECONDARY_KEY_NAME = "secondary"
FOREIGN_KEY_PREFIX = "fk"
IGNORED_TABLES = frozenset({"alembic_version"})


def _is_secondary_key(name: str | None) -> bool:
    """Index/contrainte unique nommé SECONDARY (MySQL) ou <table>_secondary (PostgreSQL)."""
    if not name:
        return False
    lowered = name.lower()
    return lowered == SECONDARY_KEY_NAME or lowered.endswith("_" + SECONDARY_KEY_NAME)


def _is_framework_foreign_key(fk: dict[str, Any]) -> bool:
    return str(fk.get("name") or "").lower().startswith(FOREIGN_KEY_PREFIX)


def _suffix_after_first_underscore(name: str) -> str:
    """Équivalent de TRIM(SUBSTR(name, LOCATE('_', name))) : '' si pas de '_'."""
    position = name.find("_")
    return name[position:].strip() if position >= 0 else ""


class SchemaInfo:
    """Lecture de la structure de la base, indépendante du SGBD."""

    def __init__(self, engine: Engine) -> None:
        self.inspector = inspect(engine)
        self.dialect = engine.dialect
        self.tables = sorted(t for t in self.inspector.get_table_names() if t not in IGNORED_TABLES)

    def primary_key_fields(self, table: str) -> list[str]:
        """Colonnes de la clé primaire, dans l'ordre des colonnes de la table."""
        pk_columns = set(self.inspector.get_pk_constraint(table).get("constrained_columns") or [])
        return [
            col["name"] for col in self.inspector.get_columns(table) if col["name"] in pk_columns
        ]

    def secondary_key_fields(self, table: str) -> list[str]:
        """Colonnes de la clé secondaire, dans l'ordre de l'index."""
        for uc in self.inspector.get_unique_constraints(table):
            if _is_secondary_key(uc.get("name")):
                return list(uc["column_names"])
        for index in self.inspector.get_indexes(table):
            if index.get("unique") and _is_secondary_key(index.get("name")):
                return [c for c in index["column_names"] if c is not None]
        pk = self.inspector.get_pk_constraint(table)
        if _is_secondary_key(pk.get("name")):
            return list(pk.get("constrained_columns") or [])
        return []

    def has_secondary_key(self, table: str) -> bool:
        return bool(self.secondary_key_fields(table))

    def foreign_keys(self, table: str) -> dict[str, str]:
        """Dictionnaire colonne FK -> table référencée (toutes les FK, quel que soit leur nom)."""
        result: dict[str, str] = {}
        for fk in self.inspector.get_foreign_keys(table):
            referred = fk["referred_table"]
            if referred is None:
                continue
            for column in fk["constrained_columns"]:
                result[column] = referred
        return result

    def has_framework_foreign_key(self, table: str) -> bool:
        return any(
            _is_framework_foreign_key(dict(fk)) for fk in self.inspector.get_foreign_keys(table)
        )

    def has_any_key(self, table: str) -> bool:
        """Table ayant au moins une PK, une contrainte unique ou une FK."""
        return bool(
            self.primary_key_fields(table)
            or self.inspector.get_unique_constraints(table)
            or any(index.get("unique") for index in self.inspector.get_indexes(table))
            or self.inspector.get_foreign_keys(table)
        )

    def quote(self, identifier: str) -> str:
        """Quote un identifiant lu dans la base, seulement si nécessaire, selon le dialecte."""
        return str(self.dialect.identifier_preparer.quote(identifier))


def tables_without_secondary_key(schema: SchemaInfo) -> list[str]:
    """Tables sans clé secondaire, interdites par le framework."""
    return [t for t in schema.tables if schema.has_any_key(t) and not schema.has_secondary_key(t)]


def tables_with_primary_key_naming_error(schema: SchemaInfo) -> list[str]:
    """Tables XXXX_name dont la clé primaire (mono-colonne) ne s'appelle pas id_name."""
    wrong: list[str] = []
    for table in schema.tables:
        pk = schema.primary_key_fields(table)
        if len(pk) == 1 and (
            _suffix_after_first_underscore(table).lower()
            != _suffix_after_first_underscore(pk[0]).lower()
        ):
            wrong.append(table)
    return wrong


def link_tables(schema: SchemaInfo) -> list[str]:
    """Tables de transition : clé primaire composée d'au moins 2 attributs."""
    return [t for t in schema.tables if len(schema.primary_key_fields(t)) >= 2]


def linked_tables(schema: SchemaInfo) -> list[str]:
    """Tables liées (FK du framework) qui ne sont pas des tables de transition."""
    links_set = set(link_tables(schema))
    return [t for t in schema.tables if schema.has_framework_foreign_key(t) and t not in links_set]


def leaf_tables(schema: SchemaInfo) -> list[str]:
    """Tables feuilles : sans FK du framework."""
    return [
        t
        for t in schema.tables
        if schema.has_any_key(t) and not schema.has_framework_foreign_key(t)
    ]
