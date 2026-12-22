"""L'enseignant qui fait la demande, et ce que son effacement retire."""

import re
import unicodedata
from dataclasses import dataclass

# Les mêmes formes que l'import de l'API (`import_ade/description.py`) : sans accents ni
# ligatures, les lettres seules.
LIGATURES = str.maketrans({"Œ": "OE", "Æ": "AE"})
PROVISIONAL_PATTERN = re.compile(r"\(\s*PROVISOIRE\s*\)")
NOT_A_LETTER_PATTERN = re.compile(r"[^A-Z]+")


def _name_words(text: str) -> str:
    """Les mots d'un texte, entourés d'espaces pour ne comparer que des mots entiers."""
    decomposed = unicodedata.normalize("NFKD", text)
    bare = "".join(letter for letter in decomposed if not unicodedata.combining(letter))
    upper = PROVISIONAL_PATTERN.sub(" ", bare.upper().translate(LIGATURES))
    return f" {' '.join(NOT_A_LETTER_PATTERN.sub(' ', upper).split())} "


@dataclass(frozen=True)
class Teacher:
    id: int
    last_name: str
    first_name: str

    def is_named_in(self, line: str) -> bool:
        """La ligne écrit le nom et le prénom, dans un ordre ou l'autre."""
        if not (self.last_name.strip() and self.first_name.strip()):
            return False
        words = _name_words(line)
        return any(
            _name_words(full_name) in words
            for full_name in (
                f"{self.last_name} {self.first_name}",
                f"{self.first_name} {self.last_name}",
            )
        )


@dataclass(frozen=True)
class Erasure:
    """Les liens et les lignes à retirer ; `session_ids` réunit les séances des deux."""

    teacher: Teacher
    linked_session_ids: list[int]
    lines: list[tuple[int, int]]

    @property
    def session_ids(self) -> list[int]:
        return sorted({*self.linked_session_ids, *(session_id for session_id, _ in self.lines)})
