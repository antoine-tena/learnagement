"""Configuration d'Alembic : lit les modèles SQLAlchemy et l'URL de connexion du `.env`."""

import os
from logging.config import fileConfig
from pathlib import Path

import dotenv
from alembic import context
from sqlalchemy import URL, create_engine, pool

from models.schema import metadata

_APP_DIR = Path(__file__).resolve().parents[1]
dotenv.load_dotenv(_APP_DIR / ".env")
dotenv.load_dotenv(_APP_DIR.parents[1] / "deploy" / ".env")

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = metadata

_DEFAULT_INI_URL = "driver://user:pass@localhost/dbname"


def _database_url() -> URL | str:
    explicit = os.getenv("ALEMBIC_DATABASE_URL") or config.get_main_option("sqlalchemy.url")
    if explicit and explicit != _DEFAULT_INI_URL:
        return explicit
    return URL.create(
        drivername=os.getenv("DB_DRIVER", "mysql+mysqlconnector"),
        username=os.getenv("MYSQL_USER_LOGIN"),
        password=os.getenv("MYSQL_USER_PASSWORD"),
        host=os.getenv("MYSQL_SERVER"),
        port=int(os.getenv("MYSQL_PORT", "3306")),
        database=os.getenv("MYSQL_DB"),
    )


def run_migrations_offline() -> None:
    """Exécute les migrations en mode hors ligne (génération SQL)."""
    url = _database_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Exécute les migrations en mode en ligne sur la base cible."""
    connectable = create_engine(_database_url(), poolclass=pool.NullPool)

    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
