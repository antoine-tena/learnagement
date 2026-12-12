"""Les migrations de `database/migrations/` : Flyway les joue une fois, par version unique."""

import re
from collections import Counter
from pathlib import Path

VERSIONED_NAME = re.compile(r"^V(\d+)\.(\d+)\.(\d+)__\w+\.sql$")
REPEATABLE_NAME = re.compile(r"^R__\w+\.sql$")
SQL_DIR = Path(__file__).resolve().parents[2] / "database" / "migrations"


def _versioned() -> list[tuple[str, tuple[int, int, int]]]:
    migrations = []
    for path in SQL_DIR.glob("*.sql"):
        if REPEATABLE_NAME.match(path.name):
            continue
        match = VERSIONED_NAME.match(path.name)
        assert match, f"{path.name} : nom attendu VX.Y.Z__description.sql ou R__description.sql"
        major, minor, patch = (int(part) for part in match.groups())
        migrations.append((path.name, (major, minor, patch)))
    return migrations


def test_each_migration_has_its_own_version() -> None:
    counts = Counter(version for _name, version in _versioned())
    shared = {version for version, count in counts.items() if count > 1}
    assert not shared, f"versions en double : {shared}"


def test_alphabetical_order_follows_versions() -> None:
    migrations = _versioned()
    by_name = [name for name, _version in sorted(migrations)]
    in_version_order = sorted(migrations, key=lambda pair: (pair[1], pair[0]))
    by_version = [name for name, _version in in_version_order]
    assert by_name == by_version


def test_triggers_are_repeatable_migration() -> None:
    assert (SQL_DIR / "R__trigger_init.sql").is_file()
    assert not (SQL_DIR / "V0.99.0__trigger_init.sql").exists()


RENAMED_BY_V0_5_0 = ("MOB_wishes", "MOB_filiere_quotas", "id_quota", "`intitulé`")
POSTGRES_TEST = "launcher/tests/test_postgres_migration.py"  # cite les anciens noms
CODE_DIRS = ("app/api", "app/web", "app/dashboards", "launcher")


def _versions_in(directory: Path) -> set[tuple[int, int, int]]:
    versions = set()
    for path in directory.glob("V*.sql"):
        match = VERSIONED_NAME.match(path.name)
        assert match, path.name
        major, minor, patch = (int(part) for part in match.groups())
        versions.add((major, minor, patch))
    return versions


def test_postgres_chain_follows_mysql_from_v0_5_0() -> None:
    mysql_versions = {version for version in _versions_in(SQL_DIR) if version >= (0, 5, 0)}
    postgres_versions = _versions_in(SQL_DIR.parent / "migrations-postgres")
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
