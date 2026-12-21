from __future__ import annotations

from pathlib import Path

from launcher.db_backup.settings import SQL_DIR, POST_LOAD_PATTERN, _VERSION_RE


#############################################################
# Versions et scripts

def parse_version(filename: str) -> tuple[int, ...] | None:
    """'V0.3.8_clean_CAS_login.sql' -> (0, 3, 8). Ignore un éventuel préfixe d'ordre '0007_'."""
    match = _VERSION_RE.match(filename)
    return tuple(int(x) for x in match.group(1).split(".")) if match else None


def version_str(version: tuple[int, ...]) -> str:
    return ".".join(str(x) for x in version)


def is_post_load(filename: str) -> bool:
    return bool(POST_LOAD_PATTERN.search(filename))


def schema_scripts(sql_dir: Path = SQL_DIR) -> list[Path]:
    """Scripts de schéma versionnés (hors post-chargement), triés par version puis par nom."""
    files = [f for f in sql_dir.glob("V*.sql") if parse_version(f.name) and not is_post_load(f.name)]
    return sorted(files, key=lambda f: (parse_version(f.name), f.name))


def post_load_scripts(sql_dir: Path = SQL_DIR) -> list[Path]:
    files = [f for f in sql_dir.glob("V*.sql") if parse_version(f.name) and is_post_load(f.name)]
    return sorted(files, key=lambda f: (parse_version(f.name), f.name))


def code_schema_version(sql_dir: Path = SQL_DIR) -> tuple[int, ...] | None:
    """Version du schéma attendue par le code (dernier script de database/migrations)."""
    scripts = schema_scripts(sql_dir)
    return parse_version(scripts[-1].name) if scripts else None
