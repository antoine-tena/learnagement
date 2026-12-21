"""Le texte SQL de l'API s'exécute à l'identique sur MySQL et PostgreSQL 17 (T-39)."""

import ast
import io
import re
import tokenize
from collections.abc import Iterator
from pathlib import Path

import pytest

from db.dialect import distinct_list, upsert_clause
from system.access_auth.tree import unquote_identifiers

API_DIR = Path(__file__).resolve().parents[1]
PG_SCHEMA_PATH = (
    API_DIR.parents[1] / "database" / "migrations-postgres" / "V0.4.6__schema_init_postgres.sql"
)
SQL_PATTERN = re.compile(r"\b(SELECT|UPDATE|INSERT INTO|DELETE FROM|GROUP BY|ORDER BY)\b")
MYSQL_ONLY_PATTERNS = (
    r"`\w[^`\n]*`(?=\s*(,|FROM|\)|$))",
    r"(?i)\bifnull\(",
    r"ON DUPLICATE KEY",
    r"GROUP_CONCAT",
    r"AS DOUBLE\)",
    r"(?m)^\s*#",
    r"\bSET\s+[a-z]{1,3}\.\w+\s*=",
    r"COALESCE\(\w+\.mobility_\w+, 'N/A'\)",
    r"(?i)\bsum\([\w.]+\)\s+FROM\b",
    r"(?<!\()\bLNM_\w+\.\w+ LIKE\b",
    r"LIMIT 1\s+\), 'N/A'\)",
    r"/ MAQUETTE_module\.|/ \(COALESCE",
)


def mixed_case_columns() -> set[str]:
    """Les colonnes à casse mixte, telles que le schéma PostgreSQL les cite."""
    schema = PG_SCHEMA_PATH.read_text(encoding="utf-8")
    return set(re.findall(r'^\s+"(\w*[A-Z]\w*)" ', schema, re.MULTILINE)) | {"ExplicitSecondaryK"}


def sql_strings() -> Iterator[tuple[str, str]]:
    """Les chaînes SQL du code de l'API (dialect.py, qui choisit selon le moteur, excepté)."""
    for path in sorted(API_DIR.rglob("*.py")):
        relative = path.relative_to(API_DIR)
        if {".venv", "tests"} & set(relative.parts) or relative.as_posix() == "db/dialect.py":
            continue
        source = io.StringIO(path.read_text(encoding="utf-8"))
        for token in tokenize.generate_tokens(source.readline):
            is_text = token.type in (tokenize.STRING, tokenize.FSTRING_MIDDLE)
            if is_text and SQL_PATTERN.search(token.string):
                text = token.string
                if token.type == tokenize.STRING and not text.startswith(("f", "F")):
                    text = ast.literal_eval(text)
                yield relative.as_posix(), text


def test_mixed_case_columns_are_quoted() -> None:
    """Sans guillemets, PostgreSQL met le nom en minuscules et ne trouve pas la colonne."""
    names = "|".join(sorted(mixed_case_columns()))
    unquoted = re.compile(rf"(?<![\w:])(?<!%\()({names})(?!\w)")
    quoted_text = re.compile(r""" "[^"\n]*" | '[^'\n]*' """, re.VERBOSE)

    offenders = [
        f"{path} : {match[1]}"
        for path, text in sql_strings()
        for match in unquoted.finditer(quoted_text.sub(" ", text))
    ]

    assert len(mixed_case_columns()) == 16
    assert offenders == []


@pytest.mark.parametrize("pattern", MYSQL_ONLY_PATTERNS)
def test_no_mysql_only_syntax(pattern: str) -> None:
    offenders = [path for path, text in sql_strings() if re.search(pattern, text)]

    assert offenders == []


@pytest.mark.parametrize(
    ("db_engine", "expected"),
    [
        ("mysql", "ON DUPLICATE KEY UPDATE url = VALUES(url)"),
        ("postgres", "ON CONFLICT (id_etudiant) DO UPDATE SET url = EXCLUDED.url"),
    ],
)
def test_upsert_clause_follows_the_engine(
    monkeypatch: pytest.MonkeyPatch, db_engine: str, expected: str
) -> None:
    monkeypatch.setenv("DB_ENGINE", db_engine)

    assert upsert_clause("id_etudiant", ("url",)) == expected


@pytest.mark.parametrize(
    ("db_engine", "expected"),
    [
        ("mysql", "GROUP_CONCAT(DISTINCT code ORDER BY code SEPARATOR ', ')"),
        ("postgres", "STRING_AGG(DISTINCT code, ', ' ORDER BY code)"),
    ],
)
def test_distinct_list_follows_the_engine(
    monkeypatch: pytest.MonkeyPatch, db_engine: str, expected: str
) -> None:
    monkeypatch.setenv("DB_ENGINE", db_engine)

    assert distinct_list("code") == expected


def test_access_screen_shows_columns_without_quotes() -> None:
    sql = 'SELECT MAQUETTE_module."ECTS", "hCM", nom AS "Nom" FROM MAQUETTE_module'

    assert (
        unquote_identifiers(sql)
        == 'SELECT MAQUETTE_module.ECTS, hCM, nom AS "Nom" FROM MAQUETTE_module'
    )
