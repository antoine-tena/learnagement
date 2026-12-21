"""Le fichier suivi des branches examinées : le sha vu et la décision, sans nom ni adresse mail."""

import json
import re
import tomllib
from pathlib import Path

TRACKING_HEADER = """\
# Les branches d'upstream examinées (docs/git.md) : le commit vu et la décision prise. Une branche
# n'est plus signalée tant qu'elle reste à ce commit. Ni nom de personne ni adresse mail ici.
# Écrit par : python3 .github/scripts/student_branches.py --mark <branche> --decision "…"
"""
EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")


def read_tracking(path: Path) -> dict[str, dict[str, str]]:
    """Branche vers son sha vu et sa décision ; un fichier mal formé arrête la commande."""
    if not path.exists():
        return {}
    entries = tomllib.loads(path.read_text("utf-8"))
    for name, entry in entries.items():
        keys = ("sha", "decision")
        if not isinstance(entry, dict) or not all(isinstance(entry.get(key), str) for key in keys):
            raise ValueError(f"{path} : [{name!r}] doit porter un `sha` et une `decision`.")
    return entries


def mark_branch(path: Path, name: str, sha: str, decision: str) -> None:
    if not decision.strip():
        raise ValueError("La décision est vide.")
    if EMAIL_PATTERN.search(decision):
        raise ValueError("La décision ne doit porter aucune adresse mail.")
    entries = read_tracking(path) | {name: {"sha": sha, "decision": decision.strip()}}
    # Une chaîne JSON est une chaîne TOML valide.
    blocks = [
        f"\n[{json.dumps(branch, ensure_ascii=False)}]\n"
        f"sha = {json.dumps(entry['sha'])}\n"
        f"decision = {json.dumps(entry['decision'], ensure_ascii=False)}\n"
        for branch, entry in sorted(entries.items())
    ]
    path.write_text(TRACKING_HEADER + "".join(blocks), "utf-8")
