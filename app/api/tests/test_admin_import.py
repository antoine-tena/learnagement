from contextlib import contextmanager
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from user import LNM_admin
from user.LNM_admin import StudentsImportPayload, analyse_import, run_import

PROMOS = [{"id_promo": 3, "promo": "IDU FISE 4 Annecy"}, {"id_promo": 5, "promo": "SEA FISE 3 Annecy"}]
EXISTING = [{"id_etudiant": 1, "mail": "old@u.fr"}]


def student(nom, mail, **extra):
    return {"nom": nom, "prenom": "p", "mail": mail, **extra}


def payload(students, **kw):
    return StudentsImportPayload(etudiants=students, **kw)


# ─────────────── analyse_import (logique pure) ───────────────

class TestAnalyseImport:

    def test_promo_par_defaut_par_nom_et_surcharge_par_etudiant(self):
        p = payload([student("A", "a@u.fr"),
                     student("B", "b@u.fr", promo="sea fise 3 annecy"),
                     student("C", "c@u.fr", id_promo=5)],
                    promo="IDU FISE 4 Annecy")
        r = analyse_import(p, PROMOS, EXISTING)
        assert [s["id_promo"] for s in r["to_create"]] == [3, 5, 5]
        assert r["errors"] == [] and r["skipped"] == []

    def test_normalisation_mail_et_espaces(self):
        p = payload([student("  A ", " A@U.FR ")], id_promo=3)
        r = analyse_import(p, PROMOS, EXISTING)
        assert r["to_create"][0] == {"nom": "A", "prenom": "p", "mail": "a@u.fr", "id_promo": 3}

    def test_existant_est_une_erreur_par_defaut(self):
        r = analyse_import(payload([student("A", "old@u.fr")], id_promo=3), PROMOS, EXISTING)
        assert r["to_create"] == [] and "déjà existant" in r["errors"][0]["message"]

    # Login was removed from to_create
    # def test_existant_par_login_ignore_avec_skip_existing(self):
    #     p = payload([student("A", "new@u.fr")], id_promo=3, skip_existing=True)
    #     r = analyse_import(p, PROMOS, EXISTING)
    #     assert r["to_create"] == [] and r["errors"] == [] and r["skipped"][0]["index"] == 0

    def test_doublons_dans_le_fichier(self):
        p = payload([student("A", "a@u.fr"),
                     student("B", "a@u.fr"),
                     student("C", "c@u.fr")], id_promo=3)
        r = analyse_import(p, PROMOS, EXISTING)
        assert [e["index"] for e in r["errors"]] == [1]
        assert [s["mail"] for s in r["to_create"]] == ["a@u.fr", "c@u.fr"]

    def test_promo_inconnue_ou_absente(self):
        p = payload([student("A", "a@u.fr", id_promo=99),
                     student("B", "b@u.fr", promo="inconnue"),
                     student("C", "c@u.fr", )])
        r = analyse_import(p, PROMOS, EXISTING)
        assert len(r["errors"]) == 3 and r["to_create"] == []


class TestValidationModele:

    def test_mail_invalide(self):
        with pytest.raises(ValidationError):
            payload([student("A", "pas-un-mail")])

    def test_champ_obligatoire_vide(self):
        with pytest.raises(ValidationError):
            payload([student("", "a@u.fr")])

    def test_liste_vide_refusee(self):
        with pytest.raises(ValidationError):
            payload([])


# ─────────────── run_import (transaction simulée) ───────────────

@pytest.fixture
def fake_db(monkeypatch):
    inserted, state = [], {"closed_ok": False}

    @contextmanager
    def fake_connection():
        yield "conn"
        state["closed_ok"] = True  # sortie sans exception = commit

    def fake_db_request(user, request, conn=None):
        assert conn == "conn"  # tout passe par la même transaction
        if "FROM LNM_promo" in request.request:
            return PROMOS
        if "FROM LNM_etudiant" in request.request:
            return EXISTING
        inserted.append(request.params)
        return []

    monkeypatch.setattr(LNM_admin, "get_connection", fake_connection)
    monkeypatch.setattr(LNM_admin, "db_request", fake_db_request)
    return inserted, state


USER = MagicMock(id=1)


class TestRunImport:

    def test_import_ok(self, fake_db):
        inserted, _ = fake_db
        r = run_import(payload([student("A", "a@u.fr"), student("B", "b@u.fr")], id_promo=3), USER)
        assert r["committed"] and r["created"] == 2 and len(inserted) == 2

    def test_dry_run_n_ecrit_rien(self, fake_db):
        inserted, _ = fake_db
        r = run_import(payload([student("A", "a@u.fr")], id_promo=3, dry_run=True), USER)
        assert r["creatable"] == 1 and r["created"] == 0 and not r["committed"] and inserted == []

    def test_une_erreur_annule_tout(self, fake_db):
        inserted, _ = fake_db
        r = run_import(payload([student("A", "a@u.fr"), student("B", "old@u.fr")], id_promo=3), USER)
        assert not r["committed"] and r["created"] == 0 and len(r["errors"]) == 1 and inserted == []