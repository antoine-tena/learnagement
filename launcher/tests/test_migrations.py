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
