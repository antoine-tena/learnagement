"""Unicité sans la casse et arrondis, comme sous MySQL (learnagement#T-39)."""

import re
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "database" / "migrations-postgres"


def _renames_after_schema() -> dict[str, str]:
    """Les noms de tables et de colonnes que V0.5.0 change après la création du schéma."""
    sql = (MIGRATIONS_DIR / "V0.5.0__migration_step_2_postgre.sql").read_text(encoding="utf-8")
    renames = re.findall(r"ALTER TABLE (\w+) RENAME TO (\w+);", sql)
    renames += re.findall(r"RENAME COLUMN (\"?[\wé]+\"?) TO (\w+);", sql)
    return dict(renames)


def _versioned_sql() -> str:
    paths = sorted(MIGRATIONS_DIR.glob("V*.sql"))
    return "\n".join(path.read_text(encoding="utf-8") for path in paths)


def _rekeyed_tables(sql: str) -> set[str]:
    """Les tables dont une migration retire la clé secondaire du schéma initial."""
    return {name.lower() for name in re.findall(r"DROP CONSTRAINT secondary_(\w+)", sql)}


def _text_unique_keys() -> list[tuple[str, str]]:
    """Les (table, colonne de texte) d'une contrainte d'unicité encore en place."""
    schema = _versioned_sql()
    renames = _renames_after_schema()
    rekeyed = _rekeyed_tables(schema)
    keys: list[tuple[str, str]] = []
    for table, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\);", schema, re.DOTALL):
        if table.lower() in rekeyed:
            continue
        texts = set(re.findall(r"^\s+(\"?[\wé]+\"?)\s+(?:VARCHAR|TEXT|CHAR)", body, re.MULTILINE))
        for columns in re.findall(r"UNIQUE\s*\(([^)]*)\)", body):
            keys += [
                (renames.get(table, table), renames.get(column.strip(), column.strip()))
                for column in columns.split(",")
                if column.strip() in texts
            ]
    return keys


def _lowered_unique_keys() -> set[tuple[str, str]]:
    """Les (table, colonne) couvertes par un index unique sur LOWER(colonne)."""
    sql = "".join(path.read_text(encoding="utf-8") for path in MIGRATIONS_DIR.glob("*.sql"))
    indexes = re.findall(r"CREATE UNIQUE INDEX (?:IF NOT EXISTS )?\w+\s+ON (\w+) \((.*)\);", sql)
    return {
        (table.lower(), column.lower())
        for table, expressions in indexes
        for column in re.findall(r"LOWER\((\w+)\)", expressions)
    }


def test_every_text_unique_key_ignores_case_as_under_mysql() -> None:
    keys = _text_unique_keys()

    assert len(keys) >= 40
    lowered = _lowered_unique_keys()
    assert [key for key in keys if (key[0].lower(), key[1].lower()) not in lowered] == []


def test_round_on_a_real_number_breaks_ties_to_even_as_mysql_does() -> None:
    functions = (MIGRATIONS_DIR / "R__mysql_functions.sql").read_text(encoding="utf-8")

    assert "round(value * power(10::DOUBLE PRECISION, decimals))" in functions
    assert "value::NUMERIC" not in functions


def test_two_students_can_do_the_same_internship_as_under_mysql() -> None:
    """`V0.5.8` retire (entreprise, intitulé) de la clé : aucun index ne doit la remettre."""
    assert "lnm_stage" not in {table for table, _ in _lowered_unique_keys()}
