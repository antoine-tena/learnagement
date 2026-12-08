import pytest
import structlog
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

import db.connection as dbc
from api.dependencies import db_request
from core.logging import compact_sql
from models.request import SQLRequest
from models.user import User

FICTIONAL_NAME = "Alice Fictive"
FICTIONAL_MAIL = "alice.fictive@example.org"
INSERT = "INSERT INTO person (name, mail)\n    VALUES (%(name)s,\t%(mail)s)"


@pytest.fixture(autouse=True)
def sqlite_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = create_engine(
        "sqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
        hide_parameters=True,
    )
    monkeypatch.setattr(dbc, "_engine", engine)
    create = SQLRequest(
        request="CREATE TABLE person (name TEXT, mail TEXT UNIQUE)",
        allowedRolesRequester="anonymous",
    )
    db_request(administrator(), create)


def administrator() -> User:
    return User(
        id=3,
        prenom="Alice",
        nom="Fictive",
        ExplicitSecondaryK=FICTIONAL_NAME,
        main_role="administratif",
        roles=["connected_user", "administratif", FICTIONAL_NAME],
    )


def insert_request() -> SQLRequest:
    return SQLRequest(
        request=INSERT,
        params={"name": FICTIONAL_NAME, "mail": FICTIONAL_MAIL},
        allowedRolesRequester="connected_user",
    )


def test_a_request_logs_its_text_and_the_user_id_only(capfd: pytest.CaptureFixture[str]) -> None:
    with structlog.testing.capture_logs() as events:
        db_request(administrator(), insert_request())
    written = f"{events}{capfd.readouterr()}"
    assert events[0]["sql"] == compact_sql(INSERT)
    assert events[0]["user_id"] == 3
    for personal in (FICTIONAL_NAME, "Alice", "Fictive", FICTIONAL_MAIL):
        assert personal not in written


def test_a_failed_request_logs_no_parameter(capfd: pytest.CaptureFixture[str]) -> None:
    db_request(administrator(), insert_request())
    with structlog.testing.capture_logs() as events, pytest.raises(HTTPException):
        db_request(administrator(), insert_request())  # mail déjà pris
    written = f"{events}{capfd.readouterr()}"
    assert "sql.request_failed" in written
    for personal in (FICTIONAL_NAME, FICTIONAL_MAIL):
        assert personal not in written


def test_the_application_engine_hides_the_parameters_of_sql_errors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(dbc, "_engine", None)
    assert dbc.get_engine().hide_parameters is True


def test_compact_sql_puts_a_request_on_one_line() -> None:
    assert compact_sql("SELECT  a,\n\tb\n FROM t ") == "SELECT a, b FROM t"
