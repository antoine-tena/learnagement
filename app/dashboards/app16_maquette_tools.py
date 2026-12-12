"""
Comparaison d'un fichier JSON de maquette avec la maquette en base
(MAQUETTE_module → MAQUETTE_module_as_learning_unit → MAQUETTE_learning_unit → LNM_promo).

Format attendu du fichier : une liste d'objets
    {"filiere": "IDU", "statut": "FISA", "annee": 3,
     "ue": "UE501 SHES - Langues",
     "module": "Anglais (LANG510_PACYFISA)",
     "cm": null, "td": 37, "tp": null}
Le code du module est le dernier groupe entre parenthèses du champ « module ».

Les fonctions de parsing et de comparaison sont pures (testables sans Dash ni backend).
"""
import base64
import json
import logging
import re
import unicodedata

import pandas as pd
from requests import HTTPError, RequestException

import app_tools

# États d'une ligne de comparaison (ordre d'affichage)
IDENTIQUE = "Identique"
MODIFIE = "Modifié"
ABSENT_BASE = "Absent de la base"
ABSENT_FICHIER = "Absent du fichier"
ETATS = [MODIFIE, ABSENT_BASE, ABSENT_FICHIER, IDENTIQUE]

HOURS = (("cm", "hCM", "CM"), ("td", "hTD", "TD"), ("tp", "hTP", "TP"))
HOURS_TOLERANCE = 0.01
# Tailles des colonnes en base : un libellé plus long du fichier est tronqué à l'import
MODULE_NAME_MAX = 80   # MAQUETTE_module.nom
UE_NAME_MAX = 50       # MAQUETTE_learning_unit.learning_unit_name

_CODE_RE = re.compile(r"\(([A-Za-z0-9_\-]+)\)\s*$")
_UE_RE = re.compile(r"^\s*(UE\w+)\s*(.*)$", re.IGNORECASE)

COLUMNS = ["etat", "ecarts", "filiere", "statut", "annee", "code_module",
           "ue_fichier", "ue_base", "nom_fichier", "nom_base",
           "cm_fichier", "cm_base", "td_fichier", "td_base", "tp_fichier", "tp_base"]


#################################
# Parsing
#################################

def normalize(text) -> str:
    """Comparaison tolérante : casse, accents composés, apostrophes typographiques, espaces."""
    if text is None:
        return ""
    text = unicodedata.normalize("NFC", str(text)).replace("’", "'").replace("‘", "'")
    return " ".join(text.split()).casefold()


def split_module(label: str) -> tuple[str | None, str]:
    """'Anglais (LANG510_PACYFISA)' -> ('LANG510_PACYFISA', 'Anglais'); 'Allemand TD' -> (None, 'Allemand TD')"""
    label = (label or "").strip()
    m = _CODE_RE.search(label)
    if not m:
        return None, label
    return m.group(1), label[:m.start()].strip()


def split_ue(label: str) -> tuple[str | None, str]:
    """'UE501 SHES - Langues' -> ('UE501', 'SHES - Langues')"""
    label = (label or "").strip()
    m = _UE_RE.match(label)
    if not m:
        return None, label
    return m.group(1).upper(), m.group(2).strip()


def _hours(value):
    if value in (None, ""):
        return None
    return float(value)


def parse_file(data) -> tuple[pd.DataFrame, list[str]]:
    """Contenu JSON déjà décodé -> (DataFrame normalisé, erreurs bloquantes)."""
    if isinstance(data, dict) and isinstance(data.get("modules"), list):  # tolère {"modules": [...]}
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
        except (TypeError, ValueError):
            errors.append(f"Entrée {i} : année ou volume horaire non numérique.")
            continue
        code, nom = split_module(item["module"])
        ue_code, ue_nom = split_ue(item.get("ue"))
        rows.append({
            "ligne": i,
            "filiere": str(item["filiere"]).strip(),
            "statut": str(item["statut"]).strip(),
            "annee": annee,
            "ue": (item.get("ue") or "").strip(),
            "ue_code": ue_code, "ue_nom": ue_nom,
            "code_module": code, "nom": nom,
            **hours,
        })
    return pd.DataFrame(rows), errors


def decode_upload(contents: str):
    """Contenu d'un dcc.Upload -> objet JSON (lève ValueError si illisible)."""
    return json.loads(base64.b64decode(contents.split(",", 1)[1]).decode("utf-8-sig"))


#################################
# Comparaison
#################################

def _same_hours(a, b) -> bool:
    """null et 0 sont équivalents (un volume absent vaut 0 h)."""
    a = 0.0 if a is None or pd.isna(a) else float(a)
    b = 0.0 if b is None or pd.isna(b) else float(b)
    return abs(a - b) <= HOURS_TOLERANCE


def _same_text(file_value, db_value, max_len) -> bool:
    f, d = normalize(file_value), normalize(db_value)
    if f == d:
        return True
    # libellé du fichier plus long que la colonne : la base en contient le début
    return len(f) > max_len and bool(d) and f.startswith(d)


def _fmt_ue(code, nom):
    return " ".join(p for p in (code, nom) if p)


def _clean(record: dict) -> dict:
    """pandas remplace None par NaN, y compris dans les colonnes texte : on revient à None."""
    return {k: (None if not isinstance(v, (str, list, dict)) and pd.isna(v) else v) for k, v in record.items()}


def _fmt_ues(ues: dict) -> str:
    return " | ".join(_fmt_ue(c, n) for c, n in sorted(ues.items(), key=lambda kv: str(kv[0])))


def _db_index(db: pd.DataFrame) -> dict:
    """{(filiere, statut, annee): {cle: module}} ; un module peut être lié à plusieurs UE/promos (sites)."""
    index = {}
    if db is None or db.empty:
        return index
    for r in db.to_dict("records"):
        r = _clean(r)
        scope = (r["filiere"], r["statut"], int(r["annee"]))
        key = r["code_module"]
        mod = index.setdefault(scope, {}).setdefault(key, {
            "code_module": r["code_module"], "nom": r["nom_module"],
            "hCM": r.get("hCM"), "hTD": r.get("hTD"), "hTP": r.get("hTP"),
            "ues": {},
        })
        mod["ues"][r["ue_code"]] = r.get("ue_nom")
    return index


def _find_in_db(modules: dict, code, nom):
    """Par code si le fichier en donne un, sinon par libellé (ex. « Allemand TD »)."""
    if code:
        return modules.get(code)
    matches = [m for m in modules.values() if normalize(m["nom"]) == normalize(nom)]
    return matches[0] if len(matches) == 1 else None


def compare(file_df: pd.DataFrame, db_df: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par module du fichier, plus une ligne par module en base absent du fichier.
    Seuls les triplets (filière, statut, année) présents dans le fichier sont comparés."""
    index = _db_index(db_df)
    out, seen = [], set()

    for f in file_df.to_dict("records"):
        f = _clean(f)
        scope = (f["filiere"], f["statut"], f["annee"])
        modules = index.get(scope, {})
        m = _find_in_db(modules, f["code_module"], f["nom"])
        row = {
            "filiere": f["filiere"], "statut": f["statut"], "annee": f["annee"],
            "code_module": f["code_module"] or "(sans code)",
            "ue_fichier": f["ue"], "nom_fichier": f["nom"],
            "cm_fichier": f["cm"], "td_fichier": f["td"], "tp_fichier": f["tp"],
            "ue_base": None, "nom_base": None, "cm_base": None, "td_base": None, "tp_base": None,
        }
        if m is None:
            out.append({**row, "etat": ABSENT_BASE, "ecarts": ""})
            continue
        if (scope, m["code_module"]) in seen:
            # même module deux fois dans le fichier pour la même promo : signalé, comparé une fois
            out.append({**row, "etat": MODIFIE, "ecarts": "Doublon dans le fichier"})
            continue
        seen.add((scope, m["code_module"]))

        ecarts = []
        if not f["code_module"]:
            row["code_module"] = m["code_module"]
            ecarts.append("Sans code")
        if not _same_text(f["nom"], m["nom"], MODULE_NAME_MAX):
            ecarts.append("Nom module")
        if f["ue_code"] not in m["ues"]:
            ecarts.append("Code UE")
        elif not _same_text(f["ue_nom"], m["ues"][f["ue_code"]], UE_NAME_MAX):
            ecarts.append("Nom UE")
        for k, db_k, label in HOURS:
            if not _same_hours(f[k], m[db_k]):
                ecarts.append(label)

        out.append({
            **row,
            "ue_base": _fmt_ues(m["ues"]),
            "nom_base": m["nom"],
            "cm_base": m["hCM"], "td_base": m["hTD"], "tp_base": m["hTP"],
            "etat": MODIFIE if ecarts else IDENTIQUE,
            "ecarts": ", ".join(ecarts),
        })

    file_scopes = set(zip(file_df["filiere"], file_df["statut"], file_df["annee"])) if not file_df.empty else set()
    for scope in sorted(file_scopes, key=str):
        for code, m in sorted(index.get(scope, {}).items(), key=lambda kv: str(kv[0])):
            if (scope, code) in seen:
                continue
            out.append({
                "filiere": scope[0], "statut": scope[1], "annee": scope[2], "code_module": code,
                "ue_fichier": None, "nom_fichier": None,
                "cm_fichier": None, "td_fichier": None, "tp_fichier": None,
                "ue_base": _fmt_ues(m["ues"]),
                "nom_base": m["nom"], "cm_base": m["hCM"], "td_base": m["hTD"], "tp_base": m["hTP"],
                "etat": ABSENT_FICHIER, "ecarts": "",
            })

    result = pd.DataFrame(out, columns=COLUMNS)
    if not result.empty:
        result["_ordre"] = result["etat"].map({e: i for i, e in enumerate(ETATS)})
        result = result.sort_values(["filiere", "statut", "annee", "_ordre", "code_module"]).drop(columns="_ordre")
    return result.reset_index(drop=True)


def summary(result: pd.DataFrame) -> pd.DataFrame:
    """Nombre de modules par promo (filière statut année) et par état."""
    if result.empty:
        return pd.DataFrame(columns=["promo", "etat", "n"])
    df = result.assign(promo=result["filiere"] + " " + result["statut"] + " " + result["annee"].astype(str))
    return df.groupby(["promo", "etat"]).size().reset_index(name="n")


#################################
# Backend
#################################

def get_maquette(token, nom_filiere) -> tuple[pd.DataFrame | None, str | None]:
    """-> (maquette en base, message d'erreur)"""
    try:
        df = app_tools.get_endpoint(
            url=app_tools.get_python_backend_url(f"/filieres/{nom_filiere}/maquette"),
            token=token)
    except HTTPError as e:
        if e.response is not None and e.response.status_code == 403:
            return None, (f"Accès refusé à la maquette {nom_filiere} : réservé au responsable des études "
                          f"et aux responsables de la filière {nom_filiere}.")
        return None, f"Erreur du backend pour {nom_filiere} : {e}"
    except RequestException as e:
        logging.exception(e)
        return None, "Backend injoignable."
    return df, None


def load_maquettes(token, filieres) -> tuple[pd.DataFrame, list[str]]:
    frames, errors = [], []
    for nom in sorted(set(filieres)):
        df, err = get_maquette(token, nom)
        if err:
            errors.append(err)
        elif df is not None and not df.empty:
            frames.append(df)
    return (pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()), errors
