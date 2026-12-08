from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from unittest.mock import MagicMock

import pytest
import structlog
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy.exc import DBAPIError

from api.dependencies import get_current_active_user
from app import app
from domains.student_import import StudentsImportPayload, analyse_import, run_import, service
from models.request import SQLRequest
from models.user import User

CONFLICT = 409
OK = 200
PERSON_CONFLICT_SQLSTATE = "45000"

PROMOS = [
    {"id_promo": 3, "promo": "IDU FISE 4 Annecy"},
    {"id_promo": 5, "promo": "SEA FISE 3 Annecy"},
]
EXISTING = [{"id_etudiant": 1, "mail": "old@u.fr"}]
type FakeDb = tuple[list[dict[str, Any]], dict[str, bool]]
OTHER_PEOPLE = [{"mail": "prof@u.fr"}, {"mail": "secretaire@u.fr"}]


def student(
    nom: str, mail: str, id_promo: int | None = None, promo: str | None = None
) -> dict[str, Any]:
    extra = {key: value for key, value in (("id_promo", id_promo), ("promo", promo)) if value}
    return {"nom": nom, "prenom": "p", "mail": mail, **extra}


def payload(
    students: list[dict[str, Any]],
    id_promo: int | None = None,
    promo: str | None = None,
    dry_run: bool = False,
    skip_existing: bool = False,
) -> StudentsImportPayload:
    return StudentsImportPayload(
        etudiants=students,
        id_promo=id_promo,
        promo=promo,
        dry_run=dry_run,
        skip_existing=skip_existing,
    )


# ─────────────── analyse_import (logique pure) ───────────────


class TestAnalyseImport:
    def test_promo_par_defaut_par_nom_et_surcharge_par_etudiant(self) -> None:
        p = payload(
            [
                student("A", "a@u.fr"),
                student("B", "b@u.fr", promo="sea fise 3 annecy"),
                student("C", "c@u.fr", id_promo=5),
            ],
            promo="IDU FISE 4 Annecy",
        )
        r = analyse_import(p, PROMOS, EXISTING)
        assert [s["id_promo"] for s in r["to_create"]] == [3, 5, 5]
        assert r["errors"] == [] and r["skipped"] == []

    def test_normalisation_mail_et_espaces(self) -> None:
        p = payload([student("  A ", " A@U.FR ")], id_promo=3)
        r = analyse_import(p, PROMOS, EXISTING)
        assert r["to_create"][0] == {"nom": "A", "prenom": "p", "mail": "a@u.fr", "id_promo": 3}

    def test_existant_est_une_erreur_par_defaut(self) -> None:
        r = analyse_import(payload([student("A", "old@u.fr")], id_promo=3), PROMOS, EXISTING)
        assert r["to_create"] == [] and "déjà existant" in r["errors"][0]["message"]

    def test_existant_ignore_avec_skip_existing(self) -> None:
        p = payload([student("A", "old@u.fr")], id_promo=3, skip_existing=True)
        r = analyse_import(p, PROMOS, EXISTING)
        assert r["to_create"] == [] and r["errors"] == [] and r["skipped"][0]["index"] == 0

    def test_doublons_dans_le_fichier(self) -> None:
        p = payload(
            [student("A", "a@u.fr"), student("B", "a@u.fr"), student("C", "c@u.fr")], id_promo=3
        )
        r = analyse_import(p, PROMOS, EXISTING)
        assert [e["index"] for e in r["errors"]] == [1]
        assert [s["mail"] for s in r["to_create"]] == ["a@u.fr", "c@u.fr"]

    def test_promo_inconnue_ou_absente(self) -> None:
        p = payload(
            [
                student("A", "a@u.fr", id_promo=99),
                student("B", "b@u.fr", promo="inconnue"),
                student("C", "c@u.fr"),
            ]
        )
        r = analyse_import(p, PROMOS, EXISTING)
        assert len(r["errors"]) == 3 and r["to_create"] == []

    def test_mail_deja_pris_par_un_enseignant_ou_un_administratif(self) -> None:
        p = payload([student("A", "PROF@u.fr"), student("B", "b@u.fr")], id_promo=3)
        r = analyse_import(p, PROMOS, EXISTING, OTHER_PEOPLE)
        assert [e["index"] for e in r["errors"]] == [0]
        assert "enseignant ou un administratif" in r["errors"][0]["message"]
        assert [s["mail"] for s in r["to_create"]] == ["b@u.fr"]

    def test_skip_existing_n_ignore_pas_un_mail_d_une_autre_personne(self) -> None:
        p = payload([student("A", "secretaire@u.fr")], id_promo=3, skip_existing=True)
        r = analyse_import(p, PROMOS, EXISTING, OTHER_PEOPLE)
        assert r["skipped"] == [] and len(r["errors"]) == 1


class TestValidationModele:
    def test_mail_invalide(self) -> None:
        with pytest.raises(ValidationError):
            payload([student("A", "pas-un-mail")])

    def test_champ_obligatoire_vide(self) -> None:
        with pytest.raises(ValidationError):
            payload([student("", "a@u.fr")])

    def test_liste_vide_refusee(self) -> None:
        with pytest.raises(ValidationError):
            payload([])


# ─────────────── run_import (transaction simulée) ───────────────


@pytest.fixture
def fake_db(monkeypatch: pytest.MonkeyPatch) -> FakeDb:
    inserted: list[dict[str, Any]] = []
    state = {"closed_ok": False}

    @contextmanager
    def fake_connection() -> Iterator[str]:
        yield "conn"
        state["closed_ok"] = True  # sortie sans exception = commit

    def fake_db_request(
        user: User, request: SQLRequest, conn: object = None
    ) -> list[dict[str, Any]]:
        assert conn == "conn"  # tout passe par la même transaction
        if "FROM LNM_promo" in request.request:
            return PROMOS
        if "FROM LNM_etudiant" in request.request:
            return EXISTING
        if "FROM LNM_enseignant" in request.request:
            return OTHER_PEOPLE
        inserted.append(request.params or {})
        return []

    monkeypatch.setattr(service, "get_connection", fake_connection)
    monkeypatch.setattr(service, "db_request", fake_db_request)
    return inserted, state


USER = MagicMock(id=1)


class TestRunImport:
    def test_import_ok(self, fake_db: FakeDb) -> None:
        inserted, _ = fake_db
        r = run_import(payload([student("A", "a@u.fr"), student("B", "b@u.fr")], id_promo=3), USER)
        assert r["committed"] and r["created"] == 2 and len(inserted) == 2

    def test_dry_run_n_ecrit_rien(self, fake_db: FakeDb) -> None:
        inserted, _ = fake_db
        r = run_import(payload([student("A", "a@u.fr")], id_promo=3, dry_run=True), USER)
        assert r["creatable"] == 1 and r["created"] == 0 and not r["committed"] and inserted == []

    def test_une_erreur_annule_tout(self, fake_db: FakeDb) -> None:
        inserted, _ = fake_db
        p = payload([student("A", "a@u.fr"), student("B", "old@u.fr")], id_promo=3)
        r = run_import(p, USER)
        assert not r["committed"] and r["created"] == 0 and len(r["errors"]) == 1 and inserted == []

    def test_un_mail_d_enseignant_est_une_erreur_claire(self, fake_db: FakeDb) -> None:
        inserted, _ = fake_db
        r = run_import(payload([student("A", "prof@u.fr")], id_promo=3), USER)
        assert not r["committed"] and inserted == []
        assert "enseignant ou un administratif" in r["errors"][0]["message"]


# ─────────────── le trigger de la base refuse un mail (V0.4.3) ───────────────


class DatabaseRefusalError(Exception):
    """Ce que le pilote MySQL lève quand la procédure de la V0.4.3 refuse une personne."""

    sqlstate = PERSON_CONFLICT_SQLSTATE


def refusing_insert(user: User, request: SQLRequest, conn: object = None) -> list[dict[str, Any]]:
    if "INSERT" in request.request:
        raise DBAPIError("INSERT INTO LNM_etudiant", None, DatabaseRefusalError("person already"))
    return {"FROM LNM_promo": PROMOS, "FROM LNM_etudiant": []}.get(
        next(
            (key for key in ("FROM LNM_promo", "FROM LNM_etudiant") if key in request.request), ""
        ),
        [],
    )


def administrator() -> User:
    return User(
        id=1,
        prenom="Admin",
        nom="Fictif",
        ExplicitSecondaryK="Administrator Administrator",
        main_role="administratif",
        roles=["connected_user", "administratif", "Administrator Administrator"],
    )


def test_a_mail_refused_by_the_database_is_a_409_not_a_500(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Un enseignant créé entre la lecture et l'écriture : seule la base le sait.
    @contextmanager
    def fake_connection() -> Iterator[str]:
        yield "conn"

    monkeypatch.setattr(service, "get_connection", fake_connection)
    monkeypatch.setattr(service, "db_request", refusing_insert)

    with pytest.raises(HTTPException) as error:
        run_import(payload([student("A", "a@u.fr")], id_promo=3), USER)

    assert error.value.status_code == CONFLICT
    assert "enseignant ou un administratif" in error.value.detail


def test_another_database_error_is_not_hidden_as_a_conflict(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class OtherDatabaseError(Exception):
        sqlstate = "23000"

    def failing(user: User, request: SQLRequest, conn: object = None) -> list[dict[str, Any]]:
        if "INSERT" in request.request:
            raise DBAPIError("INSERT", None, OtherDatabaseError())
        return PROMOS if "FROM LNM_promo" in request.request else []

    @contextmanager
    def fake_connection() -> Iterator[str]:
        yield "conn"

    monkeypatch.setattr(service, "get_connection", fake_connection)
    monkeypatch.setattr(service, "db_request", failing)

    with pytest.raises(DBAPIError):
        run_import(payload([student("A", "a@u.fr")], id_promo=3), USER)


def test_the_route_answers_409_for_a_mail_refused_by_the_database(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    @contextmanager
    def fake_connection() -> Iterator[str]:
        yield "conn"

    monkeypatch.setattr(service, "get_connection", fake_connection)
    monkeypatch.setattr(service, "db_request", refusing_insert)
    app.dependency_overrides[get_current_active_user] = administrator
    try:
        response = TestClient(app, raise_server_exceptions=False).post(
            "/admin/etudiants/", json=student("A", "a@u.fr", id_promo=3)
        )
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == CONFLICT


# ─────────────── données personnelles : rien dans les journaux ───────────────


def test_an_import_writes_no_name_or_mail_in_the_logs(
    fake_db: FakeDb, capfd: pytest.CaptureFixture[str], caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("DEBUG")
    app.dependency_overrides[get_current_active_user] = administrator
    body = {"etudiants": [student("Fictive", "alice.fictive@example.org", id_promo=3)]}
    try:
        with structlog.testing.capture_logs() as events:
            response = TestClient(app).post("/admin/etudiants/import", json=body)
    finally:
        app.dependency_overrides.clear()

    written = f"{events}{caplog.text}{capfd.readouterr()}"
    assert response.status_code == OK
    assert response.json()["data"]["created"] == 1
    for personal in ("Fictive", "alice.fictive", "example.org"):
        assert personal not in written
