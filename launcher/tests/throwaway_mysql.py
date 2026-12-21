"""Une base MySQL 8.4 jetable, montée par Flyway, pour éprouver les migrations."""

import os
import shutil
import subprocess
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import pytest

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "database" / "migrations"
MYSQL_IMAGE = "docker.io/library/mysql:8.4"
FLYWAY_IMAGE = "docker.io/flyway/flyway:11-alpine"
ROOT_PASSWORD = "testrootpw"
DATABASE_NAME = "learnagement"
STARTUP_ATTEMPTS = 90


def _container_engine() -> str | None:
    for tool in ("podman", "docker"):
        found = shutil.which(tool)
        if found and all(
            subprocess.run([found, "image", "inspect", image], capture_output=True).returncode == 0
            for image in (MYSQL_IMAGE, FLYWAY_IMAGE)
        ):
            return found
    return None


ENGINE = _container_engine()
needs_mysql = pytest.mark.skipif(
    ENGINE is None, reason="podman/docker avec images mysql:8.4 et flyway:11-alpine requis"
)


@dataclass(frozen=True)
class ThrowawayDatabase:
    container: str

    def run(self, *args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
        assert ENGINE is not None
        return subprocess.run([ENGINE, *args], input=stdin, capture_output=True, text=True)

    def sql(self, query: str) -> subprocess.CompletedProcess[str]:
        """Joue `query` sans contrôle des clés étrangères : les lignes visées suffisent au test."""
        client = ["mysql", "-h127.0.0.1", "-uroot", f"-p{ROOT_PASSWORD}", "-N", "-B"]
        client.append("--default-character-set=utf8mb4")
        script = f"SET FOREIGN_KEY_CHECKS = 0;\n{query};\n"
        return self.run("exec", "-i", self.container, *client, DATABASE_NAME, stdin=script)

    def rows(self, query: str) -> list[list[str]]:
        answer = self.sql(query)
        assert answer.returncode == 0, answer.stderr
        return [line.split("\t") for line in answer.stdout.splitlines()]

    def flyway(self, *arguments: str) -> subprocess.CompletedProcess[str]:
        url = f"jdbc:mysql://127.0.0.1:3306/{DATABASE_NAME}?allowPublicKeyRetrieval=true"
        return self.run(
            *["run", "--rm", "--network", f"container:{self.container}"],
            *["-v", f"{MIGRATIONS_DIR}:/flyway/sql:ro,Z", FLYWAY_IMAGE],
            *[f"-url={url}&useSSL=false", "-user=root", f"-password={ROOT_PASSWORD}"],
            *arguments,
        )

    def migrate(self, *options: str) -> subprocess.CompletedProcess[str]:
        return self.flyway(*options, "migrate")


def _wait_until_ready(database: ThrowawayDatabase) -> None:
    for _ in range(STARTUP_ATTEMPTS):
        if database.sql("SELECT 1").returncode == 0:
            return
        time.sleep(1)


@contextmanager
def database_migrated_to(version: str, prefix: str) -> Iterator[ThrowawayDatabase]:
    """Une base migrée jusqu'à `version`, supprimée à la sortie."""
    database = ThrowawayDatabase(f"learnagement-{prefix}-{os.getpid()}-{time.monotonic_ns()}")
    environment = [f"MYSQL_ROOT_PASSWORD={ROOT_PASSWORD}", f"MYSQL_DATABASE={DATABASE_NAME}"]
    options = [option for value in environment for option in ("-e", value)]
    database.run("run", "-d", "--rm", "--name", database.container, *options, MYSQL_IMAGE)
    try:
        _wait_until_ready(database)
        migrated = database.migrate(f"-target={version}")
        assert migrated.returncode == 0, migrated.stdout + migrated.stderr
        yield database
    finally:
        database.run("rm", "-f", "-v", database.container)
