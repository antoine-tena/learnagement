"""Les migrations de `database/migrations/` : Flyway les joue une fois, par version unique."""

import re
from collections import Counter
from pathlib import Path

import pytest

VERSIONED_NAME = re.compile(r"^V(\d+(?:\.\d+){2,3})__\w+\.sql$")
REPEATABLE_NAME = re.compile(r"^R__\w+\.sql$")
SQL_DIR = Path(__file__).resolve().parents[2] / "database" / "migrations"
POSTGRES_DIR = SQL_DIR.parent / "migrations-postgres"

type Version = tuple[int, ...]


def _version(file_name: str) -> Version:
    """Le numéro comme Flyway le compare : part par part, et `0.5.9.0` vaut `0.5.9`."""
    match = VERSIONED_NAME.match(file_name)
    assert match, f"{file_name} : nom attendu VX.Y.Z__description.sql ou R__description.sql"
    parts = [int(part) for part in match[1].split(".")]
    while parts and parts[-1] == 0:
        parts.pop()
    return tuple(parts)


def _versions_in(directory: Path) -> list[Version]:
    names = [path.name for path in directory.glob("*.sql")]
    return [_version(name) for name in names if not REPEATABLE_NAME.match(name)]


@pytest.mark.parametrize("directory", [SQL_DIR, POSTGRES_DIR], ids=["mysql", "postgres"])
def test_each_migration_has_its_own_version(directory: Path) -> None:
    counts = Counter(_versions_in(directory))
    shared = {version for version, count in counts.items() if count > 1}
    assert not shared, f"versions en double : {shared}"


def test_versions_are_ordered_by_number_not_by_name() -> None:
    names = ["V0.5.12__b.sql", "V0.5.9.1__c.sql", "V0.5.2__d.sql", "V0.5.9__a.sql"]

    assert [name[1:].split("__")[0] for name in sorted(names, key=_version)] == [
        "0.5.2",
        "0.5.9",
        "0.5.9.1",
        "0.5.12",
    ]
    assert _version("V0.5.9.0__x.sql") == _version("V0.5.9__y.sql")


def test_triggers_are_repeatable_migration() -> None:
    assert (SQL_DIR / "R__trigger_init.sql").is_file()
    assert not (SQL_DIR / "V0.99.0__trigger_init.sql").exists()


RENAMED_BY_V0_5_0 = ("MOB_wishes", "MOB_filiere_quotas", "id_quota", "`intitulé`")
POSTGRES_TEST = "launcher/tests/test_postgres_migration.py"  # cite les anciens noms
CODE_DIRS = ("app/api", "app/web", "app/dashboards", "launcher")


def test_postgres_chain_follows_mysql_from_v0_5_0() -> None:
    mysql_versions = {version for version in _versions_in(SQL_DIR) if version >= (0, 5, 0)}
    postgres_versions = set(_versions_in(POSTGRES_DIR))
    assert mysql_versions <= postgres_versions, sorted(mysql_versions - postgres_versions)


def test_code_uses_the_names_given_by_v0_5_0() -> None:
    root = SQL_DIR.parents[1]
    exempt_files = {Path(__file__).resolve(), (SQL_DIR.parents[1] / POSTGRES_TEST).resolve()}
    offenders = []
    for directory in CODE_DIRS:
        for path in (root / directory).rglob("*"):
            if not path.is_file() or path.suffix not in {".py", ".php", ".sql"}:
                continue
            if ".venv" in path.parts or "vendor" in path.parts or path.resolve() in exempt_files:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            offenders += [
                f"{path.relative_to(root)} : {old}" for old in RENAMED_BY_V0_5_0 if old in text
            ]
    assert not offenders, offenders
