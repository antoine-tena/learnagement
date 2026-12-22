import os
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import URL, Connection, Engine, create_engine

DEFAULT_DB_ENGINE = "mysql"
POSTGRES_DB_ENGINE = "postgres"
DEFAULT_MYSQL_DRIVER = "mysql+mysqlconnector"
DEFAULT_POSTGRES_DRIVER = "postgresql+psycopg"
DEFAULT_POSTGRES_PORT = 5432
POOL_TIMEOUT_SECONDS = 10
POOL_RECYCLE_SECONDS = 1800

_engine: Engine | None = None


def is_postgres() -> bool:
    """Vrai quand `DB_ENGINE` choisit PostgreSQL (`mysql` par défaut)."""
    engine_name = os.getenv("DB_ENGINE", DEFAULT_DB_ENGINE).strip().lower()
    return engine_name == POSTGRES_DB_ENGINE


def build_database_url() -> URL:
    """Construit l'URL SQLAlchemy selon `DB_ENGINE` (`mysql` par défaut, ou `postgres`)."""
    if is_postgres():
        return URL.create(
            drivername=os.getenv("DB_DRIVER", DEFAULT_POSTGRES_DRIVER),
            username=os.getenv("POSTGRES_API_USER"),
            password=os.getenv("POSTGRES_API_PASSWORD"),
            host=os.getenv("POSTGRES_SERVER"),
            port=int(os.getenv("POSTGRES_PORT", str(DEFAULT_POSTGRES_PORT))),
            database=os.getenv("POSTGRES_DB"),
        )
    return URL.create(  # gère les caractères spéciaux du mot de passe
        drivername=os.getenv("DB_DRIVER", DEFAULT_MYSQL_DRIVER),
        username=os.getenv("MYSQL_API_USER_LOGIN"),
        password=os.getenv("MYSQL_API_USER_PASSWORD"),
        host=os.getenv("MYSQL_SERVER"),
        port=int(os.getenv("MYSQL_PORT")),
        database=os.getenv("MYSQL_DB"),
    )


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        url = build_database_url()
        connect_args: dict[str, str] = {}
        if url.get_backend_name() == "mysql":
            # Les alias et identifiants entre guillemets doubles, comme en PostgreSQL.
            connect_args["init_command"] = (
                "SET SESSION sql_mode = CONCAT(@@SESSION.sql_mode, ',ANSI_QUOTES')"
            )
        _engine = create_engine(
            url,
            connect_args=connect_args,
            pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
            max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "10")),
            pool_timeout=POOL_TIMEOUT_SECONDS,
            pool_pre_ping=True,  # teste la connexion avant usage
            pool_recycle=POOL_RECYCLE_SECONDS,  # évite les "MySQL server has gone away"
            hide_parameters=True,  # une erreur SQL n'écrit pas les valeurs des paramètres
        )
    return _engine


@contextmanager
def get_connection() -> Iterator[Connection]:
    """Connexion + transaction : commit à la sortie, rollback sur exception."""
    with get_engine().begin() as conn:
        yield conn


@contextmanager
def get_read_connection() -> Iterator[Connection]:
    with get_engine().connect() as conn:
        yield conn  # fermeture = rollback implicite, retour au pool
