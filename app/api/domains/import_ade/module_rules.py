"""Reconnaît le module et le type d'une séance ; jamais de supposition."""

import re

from .description import fold, group_key
from .schemas import Element, Reason, References, Unrecognized

MODULE_CODE_PATTERN = re.compile(r"(?<![A-Za-z0-9])([A-Z]{2,5})\s?(\d{3})(_[A-Z]+)?(?![A-Za-z0-9])")
PARENTHESIZED_END_PATTERN = re.compile(r"\(([^()]+)\)\s*$")
PROGRAM_PREFIX_PATTERN = re.compile(r"^[A-Z]+")
WORD_PATTERN = re.compile(r"[A-Z0-9]+")
# Les intitulés d'ADE qui nomment autrement un type de la base.
SESSION_TYPE_ALIASES = {"EXAMEN": "EXAM", "PROJET": "PROJ"}

type Match = tuple[int | None, Unrecognized | None]


def _missed(element: Element, raw_text: str, reason: Reason) -> Match:
    return None, Unrecognized(element.value, raw_text, reason.value)


def module_codes(text: str) -> list[str]:
    found = (f"{m[1]}{m[2]}{m[3] or ''}" for m in MODULE_CODE_PATTERN.finditer(text))
    return list(dict.fromkeys(found))


def _candidates(code: str, modules: dict[str, int], group_lines: list[str]) -> list[str]:
    """Le code exact, sinon sa variante par filière : les groupes de la séance tranchent."""
    if code in modules:
        return [code]
    base, _, suffix = code.partition("_")
    if suffix:
        return [base] if base in modules else []
    variants = [known for known in modules if known.startswith(f"{code}_")]
    if len(variants) < 2:
        return variants
    programs = {
        m[0] for line in group_lines if (m := PROGRAM_PREFIX_PATTERN.match(group_key(line)))
    }
    narrowed = [known for known in variants if known.partition("_")[2] in programs]
    return narrowed or variants


def match_module(title: str, summary: str, lines: list[str], refs: References) -> Match:
    codes = module_codes(title) or module_codes(summary)
    text = title or summary
    if not codes:
        return _missed(Element.MODULE, text, Reason.NO_MODULE_CODE)
    if len(codes) > 1:
        return _missed(Element.MODULE, text, Reason.AMBIGUOUS_MODULE)
    found = _candidates(codes[0], refs.modules, lines)
    if not found:
        return _missed(Element.MODULE, codes[0], Reason.UNKNOWN_MODULE)
    if len(found) > 1:
        return _missed(Element.MODULE, codes[0], Reason.AMBIGUOUS_MODULE)
    return refs.modules[found[0]], None


def session_type_key(label: str) -> str:
    folded = fold(label).strip()
    return SESSION_TYPE_ALIASES.get(folded, folded)


def match_session_type(title: str, summary: str, refs: References) -> Match:
    """Le type entre parenthèses, sinon le seul type connu écrit en toutes lettres."""
    for text in (title, summary):
        if found := PARENTHESIZED_END_PATTERN.search(text):
            label = found[1].strip()
            known = refs.session_types.get(session_type_key(label))
            if known is None:
                return _missed(Element.SESSION_TYPE, label, Reason.UNKNOWN_SESSION_TYPE)
            return known, None
    words = {session_type_key(word) for word in WORD_PATTERN.findall(fold(summary))}
    ids = {refs.session_types[word] for word in words if word in refs.session_types}
    if len(ids) == 1:
        return ids.pop(), None
    reason = Reason.AMBIGUOUS_SESSION_TYPE if ids else Reason.NO_SESSION_TYPE
    return _missed(Element.SESSION_TYPE, summary, reason)
