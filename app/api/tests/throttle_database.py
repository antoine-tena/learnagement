"""La table des compteurs des limites, sur SQLite, pour les tests."""

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from sqlalchemy import Connection, Engine, create_engine, text
from sqlalchemy.pool import StaticPool

from repositories import throttle_counters

IN_MEMORY_URL = "sqlite:///:memory:"
URL_VARIABLE = "TEST_THROTTLE_DATABASE_URL"
CREATE_TABLE = """
    CREATE TABLE IF NOT EXISTS LNM_throttle_counter (
        counter_key VARCHAR(80) NOT NULL PRIMARY KEY,
        hits INTEGER NOT NULL,
        locked_until DOUBLE PRECISION NOT NULL DEFAULT 0,
        expires_at DOUBLE PRECISION NOT NULL
    )
"""


def engine_for(url: str) -> Engine:
    if url == IN_MEMORY_URL:  # une seule connexion : la base vit avec elle
        return create_engine(url, connect_args={"check_same_thread": False}, poolclass=StaticPool)
    return create_engine(url)


def use_engine(monkeypatch: pytest.MonkeyPatch, engine: Engine) -> None:
    @contextmanager
    def write_connection() -> Iterator[Connection]:
        with engine.begin() as conn:
            yield conn

    @contextmanager
    def read_connection() -> Iterator[Connection]:
        with engine.connect() as conn:
            yield conn

    monkeypatch.setattr(throttle_counters, "get_connection", write_connection)
    monkeypatch.setattr(throttle_counters, "get_read_connection", read_connection)


def create_database(url: str) -> Engine:
    engine = engine_for(url)
    with engine.begin() as conn:
        conn.execute(text(CREATE_TABLE))
    return engine
