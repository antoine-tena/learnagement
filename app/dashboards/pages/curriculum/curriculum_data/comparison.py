"""Comparaison du fichier de maquette avec la maquette en base : pure."""

import pandas as pd

from .constants import (
    ABSENT_BASE,
    ABSENT_FICHIER,
    COLUMNS,
    ETATS,
    HOURS,
    HOURS_TOLERANCE,
    IDENTIQUE,
    MODIFIE,
    MODULE_NAME_MAX,
    UE_NAME_MAX,
)
from .parsing import normalize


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
    return {
        k: (None if not isinstance(v, (str, list, dict)) and pd.isna(v) else v)
        for k, v in record.items()
    }


def _fmt_ues(ues: dict) -> str:
    return " | ".join(_fmt_ue(c, n) for c, n in sorted(ues.items(), key=lambda kv: str(kv[0])))


def _db_index(db: pd.DataFrame) -> dict:
    """{(filiere, statut, annee): {cle: module}} ; un module peut être lié à plusieurs UE/promos (sites)."""
    index: dict[tuple[str, str, int], dict[str, dict]] = {}
    if db is None or db.empty:
        return index
    for r in db.to_dict("records"):
        r = _clean(r)
        scope = (r["filiere"], r["statut"], int(r["annee"]))
        key = r["code_module"]
        mod = index.setdefault(scope, {}).setdefault(
            key,
            {
                "code_module": r["code_module"],
                "nom": r["nom_module"],
                "hCM": r.get("hCM"),
                "hTD": r.get("hTD"),
                "hTP": r.get("hTP"),
                "ues": {},
            },
        )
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
            "filiere": f["filiere"],
            "statut": f["statut"],
            "annee": f["annee"],
            "code_module": f["code_module"] or "(sans code)",
            "ue_fichier": f["ue"],
            "nom_fichier": f["nom"],
            "cm_fichier": f["cm"],
            "td_fichier": f["td"],
            "tp_fichier": f["tp"],
            "ue_base": None,
            "nom_base": None,
            "cm_base": None,
            "td_base": None,
            "tp_base": None,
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

        out.append(
            {
                **row,
                "ue_base": _fmt_ues(m["ues"]),
                "nom_base": m["nom"],
                "cm_base": m["hCM"],
                "td_base": m["hTD"],
                "tp_base": m["hTP"],
                "etat": MODIFIE if ecarts else IDENTIQUE,
                "ecarts": ", ".join(ecarts),
            }
        )

    file_scopes = (
        set(zip(file_df["filiere"], file_df["statut"], file_df["annee"]))
        if not file_df.empty
        else set()
    )
    for scope in sorted(file_scopes, key=str):
        for code, m in sorted(index.get(scope, {}).items(), key=lambda kv: str(kv[0])):
            if (scope, code) in seen:
                continue
            out.append(
                {
                    "filiere": scope[0],
                    "statut": scope[1],
                    "annee": scope[2],
                    "code_module": code,
                    "ue_fichier": None,
                    "nom_fichier": None,
                    "cm_fichier": None,
                    "td_fichier": None,
                    "tp_fichier": None,
                    "ue_base": _fmt_ues(m["ues"]),
                    "nom_base": m["nom"],
                    "cm_base": m["hCM"],
                    "td_base": m["hTD"],
                    "tp_base": m["hTP"],
                    "etat": ABSENT_FICHIER,
                    "ecarts": "",
                }
            )

    result = pd.DataFrame(out, columns=COLUMNS)
    if not result.empty:
        result["_ordre"] = result["etat"].map({e: i for i, e in enumerate(ETATS)})
        result = result.sort_values(["filiere", "statut", "annee", "_ordre", "code_module"]).drop(
            columns="_ordre"
        )
    return result.reset_index(drop=True)


def summary(result: pd.DataFrame) -> pd.DataFrame:
    """Nombre de modules par promo (filière statut année) et par état."""
    if result.empty:
        return pd.DataFrame(columns=["promo", "etat", "n"])
    df = result.assign(
        promo=result["filiere"] + " " + result["statut"] + " " + result["annee"].astype(str)
    )
    return df.groupby(["promo", "etat"]).size().reset_index(name="n")
