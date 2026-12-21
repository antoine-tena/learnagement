"""Les questions posées à git par student_branches.py ; sans écrire ni référence ni fichier."""

import subprocess
from pathlib import Path

# Sans ces réglages, git abandonne la recherche des renommages sur le déplacement du fork, et
# signale comme conflit un fichier neuf dans un dossier qu'il a lui-même su déplacer.
GIT_SETTINGS = (
    "core.quotePath=false",
    "diff.renameLimit=100000",
    "merge.renameLimit=100000",
    "merge.directoryRenames=true",
)


class Git:
    def __init__(self, repository: Path) -> None:
        self.repository = repository

    def run(self, *arguments: str, allowed_codes: tuple[int, ...] = (0,)) -> str:
        settings = [option for setting in GIT_SETTINGS for option in ("-c", setting)]
        completed = subprocess.run(
            ["git", *settings, *arguments],
            cwd=self.repository,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
        )
        if completed.returncode not in allowed_codes:
            raise RuntimeError(f"git {' '.join(arguments)} : {completed.stderr.strip()}")
        return completed.stdout

    def fields(self, *arguments: str) -> list[str]:
        """La sortie d'une commande `-z`, découpée."""
        return [field for field in self.run(*arguments).split("\0") if field]

    def merge(self, base: str, branch: str) -> tuple[str, list[str]]:
        """L'arbre qu'un merge de la branche donnerait et ses fichiers en conflit."""
        output = self.run(
            "merge-tree", "--write-tree", "--name-only", "-z", base, branch, allowed_codes=(0, 1)
        )
        tree, *rest = output.split("\0")
        return tree, rest[: rest.index("")] if "" in rest else rest

    def blobs(self, revision: str) -> dict[str, str]:
        """Chaque fichier d'une révision et l'empreinte de son contenu."""
        entries = self.fields("ls-tree", "-r", "-z", revision)
        pairs = (entry.split("\t", 1) for entry in entries)
        return {path: description.split()[2] for description, path in pairs}
