"""Contrôle d'intégrité après migration MySQL -> PostgreSQL (learnagement#T-39).

Compare sur les deux bases :
- la liste des tables applicatives (hors `flyway_schema_history` et vues `ExplicitSecondaryKs_*`) ;
- le nom exact de chaque colonne (casse comprise : c'est la clé des réponses de l'API) ;
- le nombre de lignes par table (`COUNT(*)`) ;
- la somme de chaque colonne numérique (`SUM(...)`) ;
- côté PostgreSQL, la prochaine valeur de chaque séquence d'identifiant (au-delà du maximum).
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sqlalchemy.engine import Engine

EXCLUDED_TABLES = frozenset({"flyway_schema_history"})
EXCLUDED_PREFIX = "explicitsecondaryks_"
NUMERIC_DATA_TYPES = frozenset(
    {
        "tinyint",
        "smallint",
        "mediumint",
        "int",
        "integer",
        "bigint",
        "decimal",
        "numeric",
        "float",
        "real",
        "double",
        "double precision",
    }
)
NUMERIC_SUM_TOLERANCE = Decimal("0.001")

type TableColumns = dict[str, list[str]]
type RowCountFetcher = Callable[[str], int]
type ColumnSumFetcher = Callable[[str, str], Decimal]


@dataclass(frozen=True)
class TableDiff:
    table: str
    kind: str
    detail: str


def _is_checked_table(name: str) -> bool:
    lower = name.lower()
    return lower not in EXCLUDED_TABLES and not lower.startswith(EXCLUDED_PREFIX)


def _quote_ident(name: str, dialect: str) -> str:
    if dialect == "mysql":
        return "`" + name.replace("`", "``") + "`"
    return '"' + name.replace('"', '""') + '"'


def _column_rows(engine: Engine) -> list[tuple[str, str, str]]:
    """Les (table en minuscules, colonne, type) des tables contrôlées du schéma courant."""
    from sqlalchemy import text

    schema_expr = "DATABASE()" if engine.dialect.name == "mysql" else "current_schema()"
    query = text(
        "SELECT table_name, column_name, data_type "
        "FROM information_schema.columns "
        f"WHERE table_schema = {schema_expr} "
        "ORDER BY table_name, column_name"
    )
    with engine.connect() as conn:
        return [
            (str(table).lower(), str(column), str(data_type).lower())
            for table, column, data_type in conn.execute(query)
            if _is_checked_table(str(table))
        ]


def fetch_table_columns(engine: Engine) -> TableColumns:
    """Retourne {table_lower: [colonnes]} avec leur casse."""
    tables: TableColumns = {}
    for table, column, _data_type in _column_rows(engine):
        tables.setdefault(table, []).append(column)
    return tables


def fetch_table_numeric_columns(engine: Engine) -> TableColumns:
    """Retourne {table_lower: [colonnes numériques triées]} pour le schéma courant."""
    tables: TableColumns = {}
    for table, column, data_type in _column_rows(engine):
        columns = tables.setdefault(table, [])
        if data_type in NUMERIC_DATA_TYPES:
            columns.append(column)
    return tables


def compare_column_names(
    mysql_columns: TableColumns, postgres_columns: TableColumns
) -> list[TableDiff]:
    """Les colonnes d'un seul côté, dans les tables présentes des deux côtés."""
    diffs: list[TableDiff] = []
    for table in sorted(set(mysql_columns) & set(postgres_columns)):
        source, target = set(mysql_columns[table]), set(postgres_columns[table])
        diffs += [
            TableDiff(table, "column_name", f"{column} : seulement dans MySQL")
            for column in sorted(source - target)
        ]
        diffs += [
            TableDiff(table, "column_name", f"{column} : seulement dans PostgreSQL")
            for column in sorted(target - source)
        ]
    return diffs


def _make_count_fetcher(engine: Engine, raw_names: dict[str, str]) -> RowCountFetcher:
    from sqlalchemy import text

    dialect = engine.dialect.name

    def fetch(table_lower: str) -> int:
        ident = _quote_ident(raw_names.get(table_lower, table_lower), dialect)
        with engine.connect() as conn:
            value = conn.execute(text(f"SELECT COUNT(*) FROM {ident}")).scalar_one()
        return int(value)

    return fetch


def _make_sum_fetcher(engine: Engine, raw_names: dict[str, str]) -> ColumnSumFetcher:
    from sqlalchemy import text

    dialect = engine.dialect.name

    def fetch(table_lower: str, column: str) -> Decimal:
        table_ident = _quote_ident(raw_names.get(table_lower, table_lower), dialect)
        col_ident = _quote_ident(column, dialect)
        with engine.connect() as conn:
            value = conn.execute(
                text(f"SELECT COALESCE(SUM({col_ident}), 0) FROM {table_ident}")
            ).scalar_one()
        return Decimal(str(value))

    return fetch


def _raw_table_names(engine: Engine) -> dict[str, str]:
    from sqlalchemy import text

    dialect = engine.dialect.name
    schema_expr = "DATABASE()" if dialect == "mysql" else "current_schema()"
    query = text(
        "SELECT table_name FROM information_schema.tables "
        f"WHERE table_schema = {schema_expr} AND table_type = 'BASE TABLE'"
    )
    with engine.connect() as conn:
        return {
            str(row[0]).lower(): str(row[0])
            for row in conn.execute(query)
            if _is_checked_table(str(row[0]))
        }


def compare_databases(
    mysql_tables: TableColumns,
    postgres_tables: TableColumns,
    mysql_count: RowCountFetcher,
    postgres_count: RowCountFetcher,
    mysql_sum: ColumnSumFetcher,
    postgres_sum: ColumnSumFetcher,
) -> list[TableDiff]:
    """Compare la liste des tables, les effectifs et les sommes numériques."""
    diffs: list[TableDiff] = []
    for missing in sorted(set(mysql_tables) - set(postgres_tables)):
        diffs.append(TableDiff(missing, "missing_table", "absente de PostgreSQL"))
    for extra in sorted(set(postgres_tables) - set(mysql_tables)):
        diffs.append(TableDiff(extra, "extra_table", "absente de MySQL"))

    for table in sorted(set(mysql_tables) & set(postgres_tables)):
        diffs.extend(
            _compare_single_table(
                table,
                mysql_tables[table],
                postgres_tables[table],
                mysql_count,
                postgres_count,
                mysql_sum,
                postgres_sum,
            )
        )
    return diffs


def _compare_single_table(
    table: str,
    mysql_cols: list[str],
    postgres_cols: list[str],
    mysql_count: RowCountFetcher,
    postgres_count: RowCountFetcher,
    mysql_sum: ColumnSumFetcher,
    postgres_sum: ColumnSumFetcher,
) -> list[TableDiff]:
    diffs: list[TableDiff] = []
    src_rows = mysql_count(table)
    dst_rows = postgres_count(table)
    if src_rows != dst_rows:
        diffs.append(TableDiff(table, "row_count", f"MySQL={src_rows} != Postgres={dst_rows}"))
    pg_map = {col.lower(): col for col in postgres_cols}
    for col in mysql_cols:
        pg_col = pg_map.get(col.lower())
        if pg_col is None:
            continue
        src_sum = mysql_sum(table, col)
        dst_sum = postgres_sum(table, pg_col)
        if abs(src_sum - dst_sum) > NUMERIC_SUM_TOLERANCE:
            diffs.append(
                TableDiff(table, "numeric_sum", f"{col}: MySQL={src_sum} != Postgres={dst_sum}")
            )
    return diffs


def fetch_lagging_sequences(engine: Engine) -> list[TableDiff]:
    """Les identifiants dont la prochaine valeur est déjà prise : l'insertion échouerait."""
    from sqlalchemy import text

    query = text(
        "SELECT table_name, column_name FROM identity_sequence_states() WHERE next_id <= max_id"
    )
    with engine.connect() as conn:
        return [
            TableDiff(str(table), "sequence", f"{column} : séquence en retard sur les données")
            for table, column in conn.execute(query)
        ]


def verify_urls(mysql_url: str, postgres_url: str) -> list[TableDiff]:
    """Ouvre les deux moteurs SQLAlchemy et renvoie les écarts détectés."""
    from sqlalchemy import create_engine

    mysql_engine = create_engine(mysql_url)
    postgres_engine = create_engine(postgres_url)
    try:
        mysql_raw = _raw_table_names(mysql_engine)
        postgres_raw = _raw_table_names(postgres_engine)
        diffs = compare_column_names(
            fetch_table_columns(mysql_engine), fetch_table_columns(postgres_engine)
        ) + compare_databases(
            fetch_table_numeric_columns(mysql_engine),
            fetch_table_numeric_columns(postgres_engine),
            _make_count_fetcher(mysql_engine, mysql_raw),
            _make_count_fetcher(postgres_engine, postgres_raw),
            _make_sum_fetcher(mysql_engine, mysql_raw),
            _make_sum_fetcher(postgres_engine, postgres_raw),
        )
        return diffs + fetch_lagging_sequences(postgres_engine)
    finally:
        mysql_engine.dispose()
        postgres_engine.dispose()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Contrôle d'intégrité MySQL -> PostgreSQL.")
    for option in ("mysql", "postgres"):
        variable = f"{option.upper()}_MIGRATION_URL"
        parser.add_argument(
            f"--{option}-url", default=os.environ.get(variable, ""), help=f"défaut : ${variable}"
        )
    args = parser.parse_args(argv)
    if not args.mysql_url or not args.postgres_url:
        print("Définir --mysql-url et --postgres-url (voir --help).")
        return 2
    diffs = verify_urls(args.mysql_url, args.postgres_url)
    if not diffs:
        print("OK : tables, colonnes, effectifs et sommes identiques, séquences à jour.")
        return 0
    for diff in diffs:
        print(f"ÉCART [{diff.kind}] {diff.table} : {diff.detail}")
    return 1


if __name__ == "__main__":
    sys.exit(main())
