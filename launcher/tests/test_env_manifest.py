"""Tests du manifeste déclaratif par conteneur et scanner de couverture (learnagement#T-96)."""

import ast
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
PHP_ENV_PATTERNS = (
    re.compile(r"""getenv\(\s*["']([A-Z][A-Z0-9_]+)["']\s*\)"""),
    re.compile(r"""\$_ENV\[\s*["']([A-Z][A-Z0-9_]+)["']\s*\]"""),
)
JS_ENV_PATTERNS = (
    re.compile(r"""process\.env\.([A-Z][A-Z0-9_]+)"""),
    re.compile(r"""process\.env\[\s*["']([A-Z][A-Z0-9_]+)["']\s*\]"""),
)
SCAN_TARGETS: tuple[tuple[str, str, tuple[str, ...], tuple[re.Pattern[str], ...]], ...] = (
    ("backend", "app/api", (".py",), ()),
    ("dashboards", "app/dashboards", (".py",), ()),
    ("web", "app/web", (".php",), PHP_ENV_PATTERNS),
    ("importers", "app/importers", (".py",), ()),
    ("assistant", "app/assistant", (".py",), ()),
    ("ai_service", "app/assistant/service", (".py",), ()),
    ("frontend", "lab/javascript/nextjs", (".ts", ".tsx", ".js", ".mjs"), JS_ENV_PATTERNS),
)


ENV_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]+$")


def _is_env_target(node: ast.AST) -> ast.expr | None:
    """Retourne la clé d'un `os.getenv(...)`, `os.environ.get(...)` ou `os.environ[...]`."""
    if (
        isinstance(node, ast.Subscript)
        and isinstance(node.value, ast.Attribute)
        and node.value.attr == "environ"
        and isinstance(node.value.value, ast.Name)
        and node.value.value.id == "os"
    ):
        return node.slice
    if not isinstance(node, ast.Call) or not node.args or not isinstance(node.func, ast.Attribute):
        return None
    func = node.func
    if func.attr == "getenv" and isinstance(func.value, ast.Name) and func.value.id == "os":
        return node.args[0]
    if (
        func.attr == "get"
        and isinstance(func.value, ast.Attribute)
        and func.value.attr == "environ"
        and isinstance(func.value.value, ast.Name)
        and func.value.value.id == "os"
    ):
        return node.args[0]
    return None


def _resolve_env_name(arg: ast.expr, constants: dict[str, str]) -> str | None:
    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
        return arg.value if ENV_NAME_RE.match(arg.value) else None
    if isinstance(arg, ast.Name):
        return constants.get(arg.id)
    return None


def _collect_string_constants(tree: ast.AST) -> dict[str, str]:
    constants: dict[str, str] = {}
    for node in ast.walk(tree):
        target = (
            node.targets[0]
            if isinstance(node, ast.Assign) and len(node.targets) == 1
            else node.target
            if isinstance(node, ast.AnnAssign)
            else None
        )
        if (
            isinstance(target, ast.Name)
            and isinstance(node, (ast.Assign, ast.AnnAssign))
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
            and ENV_NAME_RE.match(node.value.value)
        ):
            constants[target.id] = node.value.value
    return constants


def _collect_env_helpers(tree: ast.AST) -> set[str]:
    """Repère les fonctions `def f(key): ... os.getenv(key) ...` locales au module."""
    helpers: set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.FunctionDef) or len(node.args.args) != 1:
            continue
        param_name = node.args.args[0].arg
        if any(
            isinstance(arg := _is_env_target(child), ast.Name) and arg.id == param_name
            for child in ast.walk(node)
        ):
            helpers.add(node.name)
    return helpers


def _scan_python_env_reads(raw_text: str) -> set[str]:
    """Détecte les lectures directes, par constante et par helper local via l'AST Python."""
    tree = ast.parse(raw_text)
    constants = _collect_string_constants(tree)
    helpers = _collect_env_helpers(tree)
    found: set[str] = set()
    for node in ast.walk(tree):
        arg = _is_env_target(node)
        if arg is None and (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in helpers
            and node.args
        ):
            arg = node.args[0]
        if arg is not None and (name := _resolve_env_name(arg, constants)):
            found.add(name)
    return found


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
        if path.suffix == ".py":
            found.update(_scan_python_env_reads(raw_text))
            continue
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
        "READONLY_SERVICE_TOKEN": "super-secret-readonly",
        "LEARNAGEMENT_API_TOKEN": "super-secret-importer",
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
        "READONLY_SERVICE_TOKEN",
        "LEARNAGEMENT_API_TOKEN",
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


def test_propagate_env_writes_the_postgres_file_when_the_engine_switches(
    instance_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(env.dotenv, "load_dotenv", lambda *args, **kwargs: True)
    env.load_env("prod")
    switched = {"DB_ENGINE": "postgres", "POSTGRES_PASSWORD": "not-a-real-password"}
    env.save_env_file(env.load_env_file(env.ENV_FILE) | switched, env.ENV_FILE)
    env.propagate_env()

    postgres_env = env.load_env_file(instance_dir / "deploy" / ".env.data_postgres")
    assert postgres_env["POSTGRES_PASSWORD"] == "not-a-real-password"
    assert not (instance_dir / "deploy" / ".env.data_mysql").exists()
