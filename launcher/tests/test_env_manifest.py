"""Tests du manifeste déclaratif par conteneur et scanner de couverture (learnagement#T-96)."""

import re
import sys
from pathlib import Path

import pytest
import yaml

from launcher import compose, env
from launcher.config import COMPOSE_FRAGMENTS, CONTAINERS
from launcher.env_propagation import (
    DEFAULT_MANIFEST_PATH,
    ENV_MANIFEST_SRC,
    REPO_ROOT,
    load_learnagement_manifest,
)
from launcher.tests.conftest import compose_variables

if str(ENV_MANIFEST_SRC) not in sys.path:
    sys.path.insert(0, str(ENV_MANIFEST_SRC))

from env_manifest import MissingVariableError, render_container_env

SKIP_DIR_PARTS = frozenset({".venv", "node_modules", ".next", "tests", "__pycache__", "vendor"})
# Variables CGI/Apache standard lues via $_SERVER en PHP (jamais issues du .env)
PHP_SERVER_BUILTINS = frozenset(
    {
        "CONTENT_LENGTH",
        "HTTPS",
        "HTTP_HOST",
        "HTTP_ORIGIN",
        "HTTP_X_FORWARDED_FOR",
        "REMOTE_ADDR",
        "REQUEST_METHOD",
        "REQUEST_URI",
        "SERVER_NAME",
    }
)
PYTHON_ENV_PATTERNS = (
    re.compile(r"""os\.environ\[\s*["']([A-Z][A-Z0-9_]+)["']\s*\]"""),
    re.compile(r"""os\.environ\.get\(\s*["']([A-Z][A-Z0-9_]+)["']"""),
    re.compile(r"""os\.getenv\(\s*["']([A-Z][A-Z0-9_]+)["']"""),
)
PHP_ENV_PATTERNS = (
    re.compile(r"""getenv\(\s*["']([A-Z][A-Z0-9_]+)["']\s*\)"""),
    re.compile(r"""\$_ENV\[\s*["']([A-Z][A-Z0-9_]+)["']\s*\]"""),
)
JS_ENV_PATTERNS = (
    re.compile(r"""process\.env\.([A-Z][A-Z0-9_]+)"""),
    re.compile(r"""process\.env\[\s*["']([A-Z][A-Z0-9_]+)["']\s*\]"""),
)
SCAN_TARGETS: tuple[tuple[str, str, tuple[str, ...], tuple[re.Pattern[str], ...]], ...] = (
    ("backend", "app/api", (".py",), PYTHON_ENV_PATTERNS),
    ("dashboards", "app/dashboards", (".py",), PYTHON_ENV_PATTERNS),
    ("web", "app/web", (".php",), PHP_ENV_PATTERNS),
    ("importers", "app/importers", (".py",), PYTHON_ENV_PATTERNS),
    ("assistant", "app/assistant", (".py",), PYTHON_ENV_PATTERNS),
    ("ai_service", "app/assistant/service", (".py",), PYTHON_ENV_PATTERNS),
    ("frontend", "lab/javascript/nextjs", (".ts", ".tsx", ".js", ".mjs"), JS_ENV_PATTERNS),
)


def _strip_line_comments(text: str, suffix: str) -> str:
    prefix = "//" if suffix in {".php", ".ts", ".tsx", ".js", ".mjs"} else "#"
    return "\n".join(line for line in text.splitlines() if not line.lstrip().startswith(prefix))


def _scan_container_reads(
    container: str,
    rel_dir: str,
    suffixes: tuple[str, ...],
    patterns: tuple[re.Pattern[str], ...],
) -> set[str]:
    base = REPO_ROOT / rel_dir
    found: set[str] = set()
    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.suffix not in suffixes:
            continue
        if any(part in SKIP_DIR_PARTS for part in path.parts):
            continue
        if container == "assistant" and "service" in path.relative_to(base).parts:
            continue
        raw_text = path.read_text(encoding="utf-8", errors="ignore")
        content = _strip_line_comments(raw_text, path.suffix)
        for pattern in patterns:
            for match in pattern.finditer(content):
                found.add(match.group(1))
    return found - PHP_SERVER_BUILTINS if container == "web" else found


def test_web_env_excludes_mysql_root_password_and_unrelated_secrets() -> None:
    manifest = load_learnagement_manifest(DEFAULT_MANIFEST_PATH)
    source = {
        "ENV": "prod",
        "INSTANCE_NAME": "prod",
        "INSTANCE_URL": "https://learn.example.org",
        "JWT_SIGNING_KEY": "a" * 64,
        "INTERNAL_PROXY_SECRET": "b" * 64,
        "MYSQL_ROOT_PASSWORD": "super-secret-mysql-root",
        "MYSQL_USER_PASSWORD": "super-secret-mysql-user",
        "MYSQL_API_USER_PASSWORD": "super-secret-mysql-api",
        "BACKUP_PASSWORD": "super-secret-backup",
        "GLITCHTIP_SECRET_KEY": "super-secret-glitchtip",
        "KEYCLOAK_ADMIN_PASSWORD": "super-secret-keycloak",
        "QDRANT_API_KEY": "super-secret-qdrant",
        "GROQ_API_KEY": "super-secret-groq",
        "NEXTAUTH_SECRET": "super-secret-nextauth",
    }

    web_env = render_container_env(manifest, "web", source, profile="prod")

    forbidden = (
        "MYSQL_ROOT_PASSWORD",
        "MYSQL_USER_PASSWORD",
        "MYSQL_API_USER_PASSWORD",
        "BACKUP_PASSWORD",
        "GLITCHTIP_SECRET_KEY",
        "KEYCLOAK_ADMIN_PASSWORD",
        "QDRANT_API_KEY",
        "GROQ_API_KEY",
        "NEXTAUTH_SECRET",
    )
    for secret_name in forbidden:
        assert secret_name not in web_env
    assert web_env["ENV"] == "prod"
    assert web_env["INTERNAL_PROXY_SECRET"] == "b" * 64


def test_missing_required_variable_names_variable_never_value() -> None:
    manifest = load_learnagement_manifest(DEFAULT_MANIFEST_PATH)
    source = {
        "ENV": "prod",
        "MYSQL_USER_PASSWORD": "do-not-leak-this-password",
    }

    with pytest.raises(MissingVariableError) as exc_info:
        render_container_env(manifest, "data_mysql", source, profile="prod")

    message = str(exc_info.value)
    assert "MYSQL_ROOT_PASSWORD" in message
    assert "do-not-leak-this-password" not in message


def test_every_code_env_read_is_declared_in_manifest() -> None:
    """Scanner : toute variable lue dans un conteneur doit être déclarée pour lui."""
    manifest = load_learnagement_manifest(DEFAULT_MANIFEST_PATH)
    missing: list[str] = []
    for container, rel_dir, suffixes, patterns in SCAN_TARGETS:
        declared = {spec.name for spec in manifest.variables_for(container)}
        reads = _scan_container_reads(container, rel_dir, suffixes, patterns)
        for var in sorted(reads - declared):
            missing.append(f"{container}: {var}")
    assert missing == [], f"Variables lues mais absentes du manifeste : {missing}"


def test_no_compose_service_mounts_full_root_env_file() -> None:
    """Aucun conteneur ne reçoit le `.env` complet en `env_file`."""
    for env_name in sorted(CONTAINERS):
        variables = compose_variables(
            ENV=env_name,
            INSTANCE_PROTOCOL="https" if env_name == "prod" else "http",
        )
        services = yaml.safe_load(compose.render_compose(CONTAINERS[env_name], variables))[
            "services"
        ]
        for service_name, config in services.items():
            env_files = config.get("env_file", [])
            assert ".env" not in env_files, f"{service_name} monte encore le .env complet"


def test_every_compose_fragment_container_is_in_manifest() -> None:
    manifest = load_learnagement_manifest(DEFAULT_MANIFEST_PATH)
    assert set(COMPOSE_FRAGMENTS) <= set(manifest.containers)


def test_propagate_env_writes_isolated_web_env_file(
    instance_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(env.dotenv, "load_dotenv", lambda *args, **kwargs: True)
    env.load_env("prod")
    web_env_path = instance_dir / "deploy" / ".env.web"
    assert web_env_path.is_file()
    web_env = env.load_env_file(web_env_path)
    assert "MYSQL_ROOT_PASSWORD" not in web_env
    assert "BACKUP_PASSWORD" not in web_env
    assert web_env["ENV"] == "prod"
