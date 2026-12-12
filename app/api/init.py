"""
Initialisation du framework BD au démarrage du backend.

- Vérifie les conventions du framework (clé secondaire présente, nommage de la clé primaire).
- (Re)crée les vues ExplicitSecondaryKs_<table>.

La structure de la base est lue via l'Inspector SQLAlchemy (moteur de db/connection.py) :
aucune requête information_schema propre à un SGBD, aucune dépendance directe à un SGBD.
"""

import dotenv
from sqlalchemy import inspect
from sqlalchemy.exc import SQLAlchemyError

from core.config import bcolors
from core.logging import logger
from db.connection import get_engine, get_connection

#dotenv.load_dotenv(".env")

# Conventions de nommage du framework
SECONDARY_KEY_NAME = "secondary"   # MySQL : UNIQUE KEY `SECONDARY` ; PostgreSQL : <table>_secondary
FOREIGN_KEY_PREFIX = "fk"          # équivalent de CONSTRAINT_NAME LIKE "FK%" (insensible à la casse)


def _is_secondary_key(name):
    """Index/contrainte unique nommé SECONDARY (MySQL) ou <table>_secondary (PostgreSQL,
    où un nom d'index doit être unique dans tout le schéma)."""
    if not name:
        return False
    name = name.lower()
    return name == SECONDARY_KEY_NAME or name.endswith("_" + SECONDARY_KEY_NAME)


def _is_framework_foreign_key(fk):
    return (fk.get("name") or "").lower().startswith(FOREIGN_KEY_PREFIX)


def _suffix_after_first_underscore(name):
    """Équivalent de TRIM(SUBSTR(name, LOCATE('_', name))) : '' si pas de '_'."""
    position = name.find("_")
    return name[position:].strip() if position >= 0 else ""


class SchemaInfo:
    """Lecture de la structure de la base, indépendante du SGBD."""

    def __init__(self, engine):
        self.inspector = inspect(engine)
        self.dialect = engine.dialect
        self.tables = sorted(self.inspector.get_table_names())  # tables seules, sans les vues

    def primary_key_fields(self, table):
        """Colonnes de la clé primaire, dans l'ordre des colonnes de la table
        (comme INFORMATION_SCHEMA.COLUMNS ... COLUMN_KEY = 'PRI')."""
        pk_columns = set(self.inspector.get_pk_constraint(table).get("constrained_columns") or [])
        return [col["name"] for col in self.inspector.get_columns(table) if col["name"] in pk_columns]

    def secondary_key_fields(self, table):
        """Colonnes de la clé secondaire, dans l'ordre de l'index."""
        for uc in self.inspector.get_unique_constraints(table):
            if _is_secondary_key(uc.get("name")):
                return list(uc["column_names"])
        for index in self.inspector.get_indexes(table):
            if index.get("unique") and _is_secondary_key(index.get("name")):
                return [c for c in index["column_names"] if c is not None]
        # Clé secondaire identique à la clé primaire, fusionnée avec elle à la migration
        pk = self.inspector.get_pk_constraint(table)
        if _is_secondary_key(pk.get("name")):
            return list(pk.get("constrained_columns") or [])
        return []

    def has_secondary_key(self, table):
        return bool(self.secondary_key_fields(table))

    def foreign_keys(self, table):
        """Dictionnaire colonne FK -> table référencée (toutes les FK, quel que soit leur nom)."""
        result = {}
        for fk in self.inspector.get_foreign_keys(table):
            for column in fk["constrained_columns"]:
                result[column] = fk["referred_table"]
        return result

    def has_framework_foreign_key(self, table):
        return any(_is_framework_foreign_key(fk) for fk in self.inspector.get_foreign_keys(table))

    def has_any_key(self, table):
        """Table présente dans KEY_COLUMN_USAGE : au moins une PK, une contrainte unique ou une FK."""
        return bool(
            self.primary_key_fields(table)
            or self.inspector.get_unique_constraints(table)
            or any(index.get("unique") for index in self.inspector.get_indexes(table))
            or self.inspector.get_foreign_keys(table)
        )

    def quote(self, identifier):
        """Quote un identifiant lu dans la base, seulement si nécessaire, selon le dialecte."""
        return self.dialect.identifier_preparer.quote(identifier)


##############################
# Vérifications du framework

def tables_without_secondary_key(schema):
    """Tables sans clé secondaire, interdites par le framework."""
    return [t for t in schema.tables if schema.has_any_key(t) and not schema.has_secondary_key(t)]


def tables_with_primary_key_naming_error(schema):
    """Tables XXXX_name dont la clé primaire (mono-colonne) ne s'appelle pas id_name."""
    wrong = []
    for table in schema.tables:
        pk = schema.primary_key_fields(table)
        if len(pk) == 1 and (_suffix_after_first_underscore(table).lower()
                             != _suffix_after_first_underscore(pk[0]).lower()):
            wrong.append(table)
    return wrong


##############################
# Structure

def link_tables(schema):
    """Tables de transition : clé primaire composée d'au moins 2 attributs."""
    return [t for t in schema.tables if len(schema.primary_key_fields(t)) >= 2]


def linked_tables(schema):
    """Tables liées (FK du framework) qui ne sont pas des tables de transition."""
    links = set(link_tables(schema))
    return [t for t in schema.tables if schema.has_framework_foreign_key(t) and t not in links]


def leaf_tables(schema):
    """Tables feuilles : sans FK du framework."""
    return [t for t in schema.tables if schema.has_any_key(t) and not schema.has_framework_foreign_key(t)]


def links(schema):
    """Liens table -> table référencée."""
    return sorted({(t, fk["referred_table"])
                   for t in schema.tables
                   for fk in schema.inspector.get_foreign_keys(t)
                   if _is_framework_foreign_key(fk)})


##############################
# Vues ExplicitSecondaryKs_<table>

def __build_secondary_key_request(schema, table):
    primary_keys_fields = schema.primary_key_fields(table)
    logger.debug(f"primary_keys_fields {table}: {primary_keys_fields}")

    foreign_keys_fields = schema.foreign_keys(table)
    logger.debug(f"foreign_keys_fields {table}: {foreign_keys_fields}")

    secondary_keys_fields = schema.secondary_key_fields(table)
    logger.debug(f"secondary_keys_fields {table}: {secondary_keys_fields}")

    q_table = schema.quote(table)
    request_as_dict = {
        "SELECT": [],
        "SELECT_PRIM": [f"{q_table}.{schema.quote(pk)}" for pk in primary_keys_fields],
        "FROM": "",
        "MAINTABLE": table,
    }

    for secondary_key_field in secondary_keys_fields:
        if secondary_key_field in foreign_keys_fields:
            # appel récursif sur la table référencée
            sub_request = __build_secondary_key_request(schema, foreign_keys_fields[secondary_key_field])

            request_as_dict["SELECT"].extend(sub_request["SELECT"])
            request_as_dict["SELECT_PRIM"].extend(sub_request["SELECT_PRIM"])

            sub_table = sub_request["MAINTABLE"]
            sub_primary = schema.primary_key_fields(sub_table)[0]
            request_as_dict["FROM"] += (
                f" JOIN {schema.quote(sub_table)}"
                f" ON {schema.quote(sub_table)}.{schema.quote(sub_primary)}"
                f" = {q_table}.{schema.quote(secondary_key_field)}"
                f"{sub_request['FROM']}"
            )
        else:
            request_as_dict["SELECT"].append(f"{q_table}.{schema.quote(secondary_key_field)}")

    return request_as_dict


def build_secondary_key_request(schema, table):
    primary_key_field = schema.primary_key_fields(table)[0]
    logger.debug(f"Primary key field {table}: {primary_key_field}")

    secondary_key_request_dict = __build_secondary_key_request(schema, table)
    logger.debug(f"Secondary key request dict {table}: {secondary_key_request_dict}")

    select_fields = ", ".join(secondary_key_request_dict["SELECT"])
    select_prim_fields = ", ".join(secondary_key_request_dict["SELECT_PRIM"])
    from_clause = f"{schema.quote(table)} {secondary_key_request_dict['FROM']}"

    # Nom de vue et alias ExplicitSecondaryK volontairement non quotés :
    # les requêtes de l'API les référencent sans guillemets.
    return f"""
        CREATE OR REPLACE VIEW ExplicitSecondaryKs_{table} AS
        SELECT {schema.quote(table)}.{schema.quote(primary_key_field)} AS id,
               CONCAT_WS(' ', {select_fields}) AS ExplicitSecondaryK,
               {select_prim_fields}
        FROM {from_clause}
    """


def init():
    engine = get_engine()
    schema = SchemaInfo(engine)

    logger.info("##############################################################")
    for table in tables_without_secondary_key(schema):
        logger.warning(bcolors.WARNING + "Warning: " + table + " has no secondary key!" + bcolors.ENDC)

    for table in tables_with_primary_key_naming_error(schema):
        logger.warning(bcolors.WARNING + "Warning: " + table + " has wrong primary key naming!" + bcolors.ENDC)

    tables = linked_tables(schema) + leaf_tables(schema)
    logger.debug(f"Tables: {tables}")

    for table in tables:
        query = None
        try:
            query = build_secondary_key_request(schema, table)
            logger.debug(f"View {table}: {query}")
            # Une transaction par vue : un échec n'annule pas les autres (indispensable en PostgreSQL).
            with get_connection() as conn:
                conn.exec_driver_sql(query)
        except (SQLAlchemyError, IndexError) as err:
            logger.error(f"Impossible de créer la vue ExplicitSecondaryKs_{table} \n {query}:\n {err}")

    logger.info(bcolors.OKGREEN + "Init BD Framework requirement done (Check previous Warning)!" + bcolors.ENDC)


if __name__ == '__main__':
    init()
