"""Le texte d'un événement ADE et les formes sous lesquelles les noms se comparent."""

import re
import unicodedata

EXPORT_STAMP_MARK = "(Exporté le:"
PROVISIONAL_PATTERN = re.compile(r"\(\s*provisoire\s*\)", re.IGNORECASE)
NON_ALPHANUMERIC_PATTERN = re.compile(r"[^A-Z0-9]+")
NON_LETTER_PATTERN = re.compile(r"[^A-Z]+")
WHOLE_PROMO_SUFFIX = "PROMO"
# NFKD ne sépare pas ces ligatures : « Œillet » et « OEILLET » sont le même nom.
LIGATURES = str.maketrans({"Œ": "OE", "Æ": "AE"})


def description_lines(description: str) -> list[str]:
    """Les lignes non vides avant la date d'export, qui change à chaque export."""
    head = description.split(EXPORT_STAMP_MARK, 1)[0]
    return [line.strip() for line in head.split("\n") if line.strip()]


def fold(text: str) -> str:
    """Majuscules sans accents ni ligatures."""
    decomposed = unicodedata.normalize("NFKD", text)
    bare = "".join(char for char in decomposed if not unicodedata.combining(char))
    return bare.upper().translate(LIGATURES)


def group_key(name: str) -> str:
    """`IDU-4-Promo`, `IDU4` et `idu_4` donnent `IDU4`."""
    key = NON_ALPHANUMERIC_PATTERN.sub("", fold(name))
    return key.removesuffix(WHOLE_PROMO_SUFFIX) or key


def name_key(name: str) -> str:
    """Un nom sans « (provisoire) », accents, traits d'union ni casse."""
    bare = PROVISIONAL_PATTERN.sub("", name)
    return NON_LETTER_PATTERN.sub(" ", fold(bare)).strip()
