"""Contrôle administrateur des doublons de numéros de personnes (learnagement#T-71)."""

import dash_bootstrap_components as dbc
import pandas as pd

from pages.checks_administratif.callbacks import (
    DUPLICATE_ALERT_TITLE,
    render_person_id_duplicates_alert,
)
from pages.checks_administratif.layout import app14_administratif_layout


def test_no_warning_when_person_ids_are_unique() -> None:
    result = render_person_id_duplicates_alert(pd.DataFrame())
    assert result == []


def test_prominent_warning_when_a_person_id_appears_in_two_tables() -> None:
    """Cas 3 (tableau de bord) : un numéro présent dans deux tables déclenche un avertissement."""
    duplicates = pd.DataFrame(
        [
            {"id": 42, "source_table": "LNM_enseignant"},
            {"id": 42, "source_table": "LNM_etudiant"},
        ]
    )

    result = render_person_id_duplicates_alert(duplicates)

    assert len(result) == 1
    alert = result[0]
    assert isinstance(alert, dbc.Alert)
    assert alert.color == "danger"
    rendered = str(alert)
    assert DUPLICATE_ALERT_TITLE in rendered
    assert "LNM_enseignant" in rendered
    assert "LNM_etudiant" in rendered


def test_checks_administratif_layout_exposes_duplicate_alert_banner() -> None:
    assert "div_person_id_duplicates_alert" in str(app14_administratif_layout)
