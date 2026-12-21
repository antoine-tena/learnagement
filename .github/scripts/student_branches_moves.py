"""Les fichiers d'une branche que notre côté a déplacés, et les numéros de migration déjà pris."""

import re
from collections import Counter
from pathlib import PurePosixPath

from student_branches_git import Git

MIGRATIONS_PATH = "database/migrations/"
# `V0.5.0__nom.sql` chez nous, parfois `V0.5.0_nom.sql` chez les étudiants.
MIGRATION_PATTERN = re.compile(r"^V(\d+(?:\.\d+)*)_.*\.sql$")


def renamed_paths(git: Git, start: str, end: str) -> dict[str, str]:
    """Ancien chemin vers nouveau chemin, entre deux révisions."""
    fields = git.fields("diff", "-M", "--diff-filter=R", "--name-status", "-z", start, end)
    return dict(zip(fields[1::3], fields[2::3], strict=True))


def moved_directories(renames: dict[str, str]) -> dict[str, str]:
    """Le dossier où sont partis la plupart des fichiers de chaque dossier renommé.

    Seuls comptent les fichiers partis sous leur nom : git rapproche aussi des fichiers presque
    vides sans rapport.
    """
    targets: dict[str, Counter[str]] = {}
    for old, new in renames.items():
        name = PurePosixPath(old).name
        if name != PurePosixPath(new).name or name == "__init__.py":
            continue
        old_parent = str(PurePosixPath(old).parent)
        targets.setdefault(old_parent, Counter())[str(PurePosixPath(new).parent)] += 1
    return {old: counts.most_common(1)[0][0] for old, counts in targets.items() if old != "."}


def new_file_target(path: str, directories: dict[str, str], ours: dict[str, str]) -> str | None:
    """Où ranger un fichier neuf d'une branche dont le dossier n'existe plus chez nous."""
    for parent in PurePosixPath(path).parents:
        old = str(parent)
        if any(our_path.startswith(f"{old}/") for our_path in ours):
            return None
        if old in directories:
            return str(PurePosixPath(directories[old]) / PurePosixPath(path).relative_to(parent))
    return None


def moved_files(git: Git, fork_point: str, base: str, touched: list[str]) -> list[str]:
    """Une ligne par fichier de la branche qui n'est plus à sa place chez nous."""
    renames = renamed_paths(git, fork_point, base)
    directories = moved_directories(renames)
    ours = git.blobs(base)
    before = git.blobs(fork_point)
    lines = []
    for path in touched:
        if path in ours:
            continue
        if path in renames:
            lines.append(f"{path} -> {renames[path]}")
        elif path in before:
            lines.append(f"{path} : supprimé ou découpé chez nous")
        elif target := new_file_target(path, directories, ours):
            lines.append(f"{path} -> {target} (fichier neuf)")
    return lines


def migration_number(path: str) -> str | None:
    """Le numéro Flyway d'un fichier, sans zéros de fin : 0.5 et 0.5.0 sont le même."""
    found = MIGRATION_PATTERN.match(PurePosixPath(path).name)
    if not found:
        return None
    parts = [int(part) for part in found[1].split(".")]
    while len(parts) > 1 and parts[-1] == 0:
        parts.pop()
    return ".".join(map(str, parts))


def taken_numbers(git: Git, branch: str, base: str, added: list[str]) -> list[str]:
    """Les migrations neuves de la branche dont le numéro porte déjà un autre contenu chez nous."""
    ours = git.blobs(base)
    our_migrations = {
        migration_number(path): path for path in ours if path.startswith(MIGRATIONS_PATH)
    }
    our_migrations.pop(None, None)
    theirs = git.blobs(branch)
    lines = []
    for path in added:
        number = migration_number(path)
        if number in our_migrations and theirs[path] != ours[our_migrations[number]]:
            written = MIGRATION_PATTERN.match(PurePosixPath(path).name)[1]
            lines.append(f"V{written} : {path}, déjà pris par {our_migrations[number]}")
    return lines
