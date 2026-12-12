"""Lecture du fichier JSON de maquette : pure, sans Dash ni backend."""

import base64
import json
import unicodedata

import pandas as pd

from .constants import CODE_RE, UE_RE, HOURS


def normalize(text) -> str:
    """Comparaison tolérante : casse, accents composés, apostrophes typographiques, espaces."""
    if text is None:
        return ""
    text = unicodedata.normalize("NFC", str(text)).replace("’", "'").replace("‘", "'")
    return " ".join(text.split()).casefold()


def split_module(label: str) -> tuple[str | None, str]:
    """'Anglais (LANG510_PACYFISA)' -> ('LANG510_PACYFISA', 'Anglais'); 'Allemand TD' -> (None, 'Allemand TD')"""
    label = (label or "").strip()
    m = CODE_RE.search(label)
    if not m:
        return None, label
    return m.group(1), label[: m.start()].strip()


def split_ue(label: str) -> tuple[str | None, str]:
    """'UE501 SHES - Langues' -> ('UE501', 'SHES - Langues')"""
    label = (label or "").strip()
    m = UE_RE.match(label)
    if not m:
        return None, label
    return m.group(1).upper(), m.group(2).strip()


def _hours(value):
    if value in (None, ""):
        return None
    return float(value)


def parse_file(data) -> tuple[pd.DataFrame, list[str]]:
    """Contenu JSON déjà décodé -> (DataFrame normalisé, erreurs bloquantes)."""
    if isinstance(data, dict) and isinstance(
        data.get("modules"), list
    ):  # tolère {"modules": [...]}
        data = data["modules"]
    if not isinstance(data, list) or not data:
        return pd.DataFrame(), ["Format invalide : une liste JSON non vide est attendue."]

    rows, errors = [], []
    for i, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            errors.append(f"Entrée {i} : objet attendu.")
            continue
        missing = [k for k in ("filiere", "statut", "annee", "module") if item.get(k) in (None, "")]
        if missing:
            errors.append(f"Entrée {i} : champ(s) manquant(s) {', '.join(missing)}.")
            continue
        try:
            annee = int(item["annee"])
            hours = {k: _hours(item.get(k)) for k, _, _ in HOURS}
        except TypeError, ValueError:
            errors.append(f"Entrée {i} : année ou volume horaire non numérique.")
            continue
        code, nom = split_module(item["module"])
        ue_raw = item.get("ue")
        ue_code, ue_nom = split_ue(ue_raw if isinstance(ue_raw, str) else "")
        rows.append(
            {
                "ligne": i,
                "filiere": str(item["filiere"]).strip(),
                "statut": str(item["statut"]).strip(),
                "annee": annee,
                "ue": (item.get("ue") or "").strip(),
                "ue_code": ue_code,
                "ue_nom": ue_nom,
                "code_module": code,
                "nom": nom,
                **hours,
            }
        )
    return pd.DataFrame(rows), errors


def decode_upload(contents: str):
    """Contenu d'un dcc.Upload -> objet JSON (lève ValueError si illisible)."""
    return json.loads(base64.b64decode(contents.split(",", 1)[1]).decode("utf-8-sig"))
