"""Décomposition des champs d'événements ADE et construction des référentiels."""

import json
import re
from zoneinfo import ZoneInfo

from learnagement_scraping import _rust

from .ical_reader import parse_dt, unescape

# À INCRÉMENTER à chaque modification de la logique d'analyse :
# c'est ce qui déclenche le reparsing des anciens snapshots.
PARSER_VERSION = "1.1.0"

TZ = ZoneInfo("Europe/Paris")

DEFAULT_REFS = {
    "enseignants": [
        "VIGNAND SYLVIE",
        "SALAMATIAN MOHAMMAD-REZA",
        "CLARK JULIE",
        "ENRIQUEZ CISNEROS DIANA-IRAIS",
        "GRAY ALICE",
        "BASCOP ALEXANDRE",
        "CIMPAN SORANA",
        "PETIT WILFRIED",
        "FERRER ROMAIN",
        "ATTO ABDOURRAHMANE",
        "CHOAIB MOHAMMAD",
        "PELINKU Sara",
    ],
    "salles": ["A-C215 (52pl.)", "A-C214 (32pl.)", "A-B120 (150pl.)"],
    "groupes": [
        "IDU-4-Promo",
        "IDU-4-A",
        "IDU-4-A1",
        "IDU-4-A2",
        "IDU-4",
        "IDU-5",
        "MECA-FISE-4",
        "MECA-FISE-3",
        "SNI-4",
        "SNI-5",
    ],
    "filieres": [
        "IDU",
        "SEA",
        "MECA",
        "SNI",
        "EPU",
        "BAT",
        "EN",
        "IB",
        "EIT",
        "MC",
        "ITII",
        "Master",
    ],
    "statuts": ["FISE", "FISA"],
    "types_cours": [
        "CM",
        "TD",
        "TP",
        "EXAMEN",
        "EXAMEN SESSION 2",
        "PROJET",
        "REUNION",
        "TUTORAT",
        "ACTIVITE ASSOCIATIVE",
        "ACCUEIL-RENTREE",
    ],
}

ROOM_RE = re.compile(r"^(?P<nom>.*?)\s*\((?P<cap>\d+)\s*pl\.\)\s*$")
ROOM_ID_RE = re.compile(r"^(?P<bat>[A-Z])-(?P<salle>\S+)")
CODE_RE = re.compile(r"(?<![A-Za-z])([A-Z]{2,5})\s?(\d{3})(?!\d)")
TITLE_TYPE_RE = re.compile(r"^(?P<titre>.*?)\s*\((?P<type>[^()]*)\)\s*$")


def parse_rooms(raw_location: str, known_rooms: set[str]) -> list[dict]:
    return json.loads(_rust.parse_rooms_json(raw_location or "", known_rooms))


def parse_group(name: str, filieres: set, statuts: set, connu: bool = True) -> dict:
    return json.loads(_rust.parse_group_json(name, filieres, statuts, connu))


def looks_like_group(item: str, filieres: set) -> bool:
    """Groupe absent de la liste, mais dont le préfixe est une filière connue."""
    return _rust.looks_like_group(item, filieres)


def decode_uid(uid: str):
    """ADE60<hex> -> 'Savoie2026-2027-12759-0-5' -> (12759, [0, 5])"""
    return _rust.decode_uid(uid)


def parse_description(raw: str, refs: dict) -> dict:
    return json.loads(_rust.parse_description_json(raw, json.dumps(refs, ensure_ascii=False)))


def convert_event(ev: dict, refs: dict, known_rooms: set[str]) -> dict:
    start, end = parse_dt(ev["DTSTART"]), parse_dt(ev["DTEND"])
    desc = parse_description(ev.get("DESCRIPTION", ""), refs)
    summary = unescape(ev.get("SUMMARY", "")).strip()
    m = CODE_RE.search(desc["titre"] or "") or CODE_RE.search(summary)
    start_l, end_l = start.astimezone(TZ), end.astimezone(TZ)
    groupes = desc["groupes"]
    id_activite, uid_indices = decode_uid(ev.get("UID"))

    return {
        "uid": ev.get("UID"),
        "id_activite": id_activite,
        "uid_indices": uid_indices,
        "resume": summary,
        "code_matiere": f"{m.group(1)}{m.group(2)}" if m else None,
        "titre": desc["titre"],
        "nom_module": desc["nom_module"],
        "code_ue": desc["code_ue"],
        "type_cours": desc["type_cours"],
        "type_connu": desc["type_connu"],
        "debut": start_l.isoformat(),
        "fin": end_l.isoformat(),
        "debut_utc": start.isoformat(),
        "fin_utc": end.isoformat(),
        "date": start_l.date().isoformat(),
        "jour_semaine": start_l.strftime("%A"),
        "duree_minutes": int((end - start).total_seconds() // 60),
        "salles": parse_rooms(ev.get("LOCATION", ""), known_rooms),
        "enseignants": desc["enseignants"],
        "groupes": groupes,
        "filieres": sorted({g["filiere"] for g in groupes if g["filiere"]}),
        "statuts": sorted({g["statut"] for g in groupes if g["statut"]}),
        "ressources": desc["ressources"],
        "non_classes": desc["non_classes"],
        "extra": desc["extra"],
        "export_le": desc["export_le"],
        "cree_le": ev.get("CREATED"),
        "modifie_le": ev.get("LAST-MODIFIED"),
        "dtstamp": ev.get("DTSTAMP"),
        "sequence": int(ev["SEQUENCE"]) if ev.get("SEQUENCE", "").isdigit() else None,
    }


def build_referentiels(events: list[dict]) -> dict:
    return {
        "enseignants": sorted({e["nom"] for ev in events for e in ev["enseignants"]}),
        "salles": sorted({(s["nom"], s["capacite"]) for ev in events for s in ev["salles"]}),
        "groupes": sorted({g["nom"] for ev in events for g in ev["groupes"]}),
        "filieres": sorted({f for ev in events for f in ev["filieres"]}),
        "statuts": sorted({s for ev in events for s in ev["statuts"]}),
        "types_cours": sorted({ev["type_cours"] for ev in events if ev["type_cours"]}),
        "modules": sorted(
            {(ev["code_matiere"], ev["nom_module"]) for ev in events if ev["code_matiere"]}
        ),
    }
