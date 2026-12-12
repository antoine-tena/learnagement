"""Comparaison fichier JSON de maquette / maquette en base (logique pure, sans backend)."""

import pandas as pd
import pytest

from pages.curriculum import curriculum_data as t
from pages.curriculum.curriculum_data.comparison import _same_text

FILE = [
    # identique (null == 0, apostrophe typographique)
    {
        "filiere": "IDU",
        "statut": "FISE",
        "annee": 3,
        "ue": "UE603 Environnement et Applications",
        "module": "Systèmes d’exploitation et Virtualisation (INFO632_IDU)",
        "cm": 10.5,
        "td": 13.5,
        "tp": None,
    },
    # volume TD différent + UE différente
    {
        "filiere": "IDU",
        "statut": "FISE",
        "annee": 3,
        "ue": "UE602 Mathématiques et algorithmique",
        "module": "Logique et Programmation (INFO631_IDU)",
        "cm": 10.5,
        "td": 12,
        "tp": 20,
    },
    # absent de la base
    {
        "filiere": "IDU",
        "statut": "FISE",
        "annee": 3,
        "ue": "UE601 Passerelle",
        "module": "Gestion financière (SHES601_PACY)",
        "cm": 10.5,
        "td": 9,
        "tp": None,
    },
    # sans code : rapproché par le libellé
    {
        "filiere": "IDU",
        "statut": "FISE",
        "annee": 3,
        "ue": "UE601 Passerelle",
        "module": "Allemand TD",
        "cm": None,
        "td": 15,
        "tp": None,
    },
    # même module, autre statut : comparé séparément
    {
        "filiere": "IDU",
        "statut": "FISA",
        "annee": 3,
        "ue": "UE603 Sciences de spécialité",
        "module": "Logique et Programmation (INFO631_IDU)",
        "cm": 10.5,
        "td": 10.5,
        "tp": 20,
    },
]

DB = pd.DataFrame(
    [
        dict(
            filiere="IDU",
            statut="FISE",
            annee=3,
            site="Annecy",
            parcour=None,
            ue_code="UE603",
            ue_nom="Environnement et Applications",
            id_module=1,
            code_module="INFO632_IDU",
            nom_module="Systèmes d'exploitation et Virtualisation",
            id_semestre=6,
            hCM=10.5,
            hTD=13.5,
            hTP=0,
        ),
        dict(
            filiere="IDU",
            statut="FISE",
            annee=3,
            site="Annecy",
            parcour=None,
            ue_code="UE603",
            ue_nom="Environnement et Applications",
            id_module=2,
            code_module="INFO631_IDU",
            nom_module="Logique et Programmation",
            id_semestre=6,
            hCM=10.5,
            hTD=10.5,
            hTP=20,
        ),
        dict(
            filiere="IDU",
            statut="FISE",
            annee=3,
            site="Annecy",
            parcour=None,
            ue_code="UE601",
            ue_nom="Passerelle",
            id_module=3,
            code_module="LANG_ALL",
            nom_module="Allemand TD",
            id_semestre=6,
            hCM=None,
            hTD=15,
            hTP=None,
        ),
        # absent du fichier
        dict(
            filiere="IDU",
            statut="FISE",
            annee=3,
            site="Annecy",
            parcour=None,
            ue_code="UE601",
            ue_nom="Passerelle",
            id_module=4,
            code_module="SPORT601",
            nom_module="Sport",
            id_semestre=6,
            hCM=None,
            hTD=21,
            hTP=None,
        ),
        # promo absente du fichier : ignorée
        dict(
            filiere="IDU",
            statut="FISE",
            annee=4,
            site="Annecy",
            parcour=None,
            ue_code="UE701",
            ue_nom="X",
            id_module=5,
            code_module="X701",
            nom_module="X",
            id_semestre=7,
            hCM=1,
            hTD=1,
            hTP=1,
        ),
        dict(
            filiere="IDU",
            statut="FISA",
            annee=3,
            site="Annecy",
            parcour=None,
            ue_code="UE603",
            ue_nom="Sciences de spécialité",
            id_module=2,
            code_module="INFO631_IDU",
            nom_module="Logique et Programmation",
            id_semestre=6,
            hCM=10.5,
            hTD=10.5,
            hTP=20,
        ),
    ]
)


@pytest.mark.parametrize(
    "label, expected",
    [
        ("Anglais (LANG510_PACYFISA)", ("LANG510_PACYFISA", "Anglais")),
        (
            "Accompagnement (la moitié des jeudis après-midi où les FISA sont présents (ACCO801_PACY)",
            (
                "ACCO801_PACY",
                "Accompagnement (la moitié des jeudis après-midi où les FISA sont présents",
            ),
        ),
        (
            "Projet 1 (Lancement et suivi) (PROJ501_PACYFISA)",
            ("PROJ501_PACYFISA", "Projet 1 (Lancement et suivi)"),
        ),
        ("Allemand TD", (None, "Allemand TD")),
    ],
)
def test_split_module(label, expected):
    assert t.split_module(label) == expected


def test_split_ue():
    assert t.split_ue("UE001 Stage Ingénieur") == ("UE001", "Stage Ingénieur")


def test_parse_file_errors():
    assert t.parse_file({})[1]
    df, errors = t.parse_file([{"filiere": "IDU", "statut": "FISE", "module": "x"}])
    assert df.empty and "annee" in errors[0]


def _by_code(result):
    return {(r["statut"], r["code_module"]): r for r in result.to_dict("records")}


def test_compare():
    file_df, errors = t.parse_file(FILE)
    assert not errors
    rows = _by_code(t.compare(file_df, DB))

    assert rows[("FISE", "INFO632_IDU")]["etat"] == t.IDENTIQUE
    assert rows[("FISE", "INFO631_IDU")]["etat"] == t.MODIFIE
    assert rows[("FISE", "INFO631_IDU")]["ecarts"] == "Code UE, TD"
    assert rows[("FISE", "SHES601_PACY")]["etat"] == t.ABSENT_BASE
    assert rows[("FISE", "LANG_ALL")]["etat"] == t.MODIFIE  # rapproché par le libellé
    assert rows[("FISE", "LANG_ALL")]["ecarts"] == "Sans code"
    assert rows[("FISE", "SPORT601")]["etat"] == t.ABSENT_FICHIER
    assert rows[("FISA", "INFO631_IDU")]["etat"] == t.IDENTIQUE
    assert ("FISE", "X701") not in rows  # promo hors fichier
    assert len(rows) == 6


def test_duplicate_in_file():
    file_df, _ = t.parse_file(FILE[:1] * 2)
    result = t.compare(file_df, DB)
    assert list(result["ecarts"]).count("Doublon dans le fichier") == 1


def test_truncated_name_is_not_a_difference():
    long_name = (
        "Législation, droit du travail, Santé au travail, ingénierie soutenable, décarbonation"
    )
    assert _same_text(long_name, long_name[:80], t.MODULE_NAME_MAX)
    assert not _same_text("Autre", "Nom", t.MODULE_NAME_MAX)
