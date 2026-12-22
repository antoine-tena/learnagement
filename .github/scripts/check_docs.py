"""La documentation tient : liens et ancres des `.md` suivis par git, numéros d'ADR uniques.

Aucun appel réseau : les adresses `http:`, `mailto:`… ne sont pas suivies. `docs/_archive/` ne se
modifie jamais, ses liens ne sont pas vérifiés.

    python .github/scripts/check_docs.py
"""

import posixpath
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ARCHIVE_PATH = "docs/_archive/"
ADR_PATTERN = re.compile(r"^docs/adr/(\d{4})-[^/]+\.md$")
FENCE_PATTERN = re.compile(r"^\s*(`{3,}|~{3,})")
CODE_SPAN_PATTERN = re.compile(r"(`+).+?\1")
# how-to.md (généré par ion-repo) cite releases/, dossier qui n'existe que si une version est prévue
ABSENT_BY_DESIGN = {("docs/backlog/how-to.md", "releases/")}
INLINE_LINK_PATTERN = re.compile(r"\]\(\s*(<[^>]*>|[^()\s]*(?:\([^()\s]*\)[^()\s]*)*)")
REFERENCE_PATTERN = re.compile(r"^ {0,3}\[[^\]^]+\]:\s+(<[^>]*>|\S+)")
EXTERNAL_PATTERN = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.IGNORECASE)
HEADING_PATTERN = re.compile(r"^ {0,3}#{1,6}\s+(.*?)(?:\s+#+)?\s*$")
HTML_ANCHOR_PATTERN = re.compile(r"<[a-z]+\s[^>]*\b(?:id|name)=[\"']([^\"']+)[\"']", re.IGNORECASE)


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Les lignes numérotées hors des blocs de code."""
    fence = ""
    kept: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        found = FENCE_PATTERN.match(line)
        if fence:
            if found and found[1].startswith(fence):
                fence = ""
        elif found:
            fence = found[1]
        else:
            kept.append((number, line))
    return kept


def slug(heading: str) -> str:
    """L'ancre que GitHub donne à un titre."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    text = re.sub(r"<[^>]+>", "", text).strip().lower()
    return re.sub(r"[^\w\- ]", "", text).replace(" ", "-")


def anchors(text: str) -> set[str]:
    seen: Counter[str] = Counter()
    found: set[str] = set()
    for _number, line in prose_lines(text):
        found.update(HTML_ANCHOR_PATTERN.findall(line))
        heading = HEADING_PATTERN.match(line)
        if heading:
            name = slug(heading[1])
            found.add(f"{name}-{seen[name]}" if seen[name] else name)
            seen[name] += 1
    return found


def links(text: str) -> list[tuple[int, str]]:
    """Les cibles des liens et des images, avec leur ligne."""
    targets: list[tuple[int, str]] = []
    for number, line in prose_lines(text):
        bare = CODE_SPAN_PATTERN.sub("code", line)
        found = INLINE_LINK_PATTERN.findall(bare) + REFERENCE_PATTERN.findall(bare)
        targets += [(number, target.strip("<>")) for target in found]
    return targets


def problem(root: Path, source: str, target: str, tracked: set[str]) -> str | None:
    """Ce qui manque à un lien relatif de `source`, ou None."""
    if not target or EXTERNAL_PATTERN.match(target):
        return None
    path, _, anchor = unquote(target).partition("#")
    if path:
        base = "" if path.startswith("/") else posixpath.dirname(source)
        path = posixpath.normpath(posixpath.join(base, path.lstrip("/")))
    else:
        path = source
    if path != "." and path not in tracked:
        return "fichier absent"
    if anchor and path.endswith(".md") and anchor not in anchors_of(root / path):
        return "ancre absente"
    return None


def anchors_of(page: Path) -> set[str]:
    return anchors(page.read_text(encoding="utf-8"))


def tracked_files(root: Path) -> list[str]:
    command = ["git", "-C", str(root), "ls-files", "-z"]
    listed = subprocess.run(command, capture_output=True, text=True, check=True).stdout
    return [name for name in listed.split("\0") if name]


def broken_links(root: Path) -> list[str]:
    files = tracked_files(root)
    folders = {str(parent) for name in files for parent in Path(name).parents}
    tracked = set(files) | folders
    errors: list[str] = []
    for source in files:
        if not source.endswith(".md") or source.startswith(ARCHIVE_PATH):
            continue
        for number, target in links((root / source).read_text(encoding="utf-8")):
            missing = problem(root, source, target, tracked)
            if missing and (source, target) not in ABSENT_BY_DESIGN:
                errors.append(f"{source}:{number}: {target} ({missing})")
    return errors


def duplicate_adr_numbers(root: Path) -> list[str]:
    numbers = Counter(
        found[1] for name in tracked_files(root) if (found := ADR_PATTERN.match(name))
    )
    return [
        f"docs/adr/: le numéro {number} sert {count} fois"
        for number, count in sorted(numbers.items())
        if count > 1
    ]


def main(root: Path) -> int:
    errors = broken_links(root) + duplicate_adr_numbers(root)
    for error in errors:
        print(error)
    print(f"{len(errors)} erreur(s) dans la documentation.")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(Path(__file__).resolve().parents[2]))
