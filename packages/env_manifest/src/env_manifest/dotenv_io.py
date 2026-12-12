"""Reading and writing .env files."""

from collections.abc import Mapping
from pathlib import Path

QUOTE_CHARS = ('"', "'")


def parse_dotenv_text(content: str) -> dict[str, str]:
    """Parse dotenv text into a key-value mapping, stripping comments and outer quotes."""
    result: dict[str, str] = {}
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in QUOTE_CHARS:
            value = value[1:-1]
        result[key.strip()] = value
    return result


def parse_dotenv(path: str | Path) -> dict[str, str]:
    """Read and parse a .env file from disk."""
    return parse_dotenv_text(Path(path).read_text(encoding="utf-8"))


def _quote_value(value: str) -> str:
    """Quote values containing '$' (single quotes) or whitespace (double quotes)."""
    if "$" in value:
        return f"'{value}'"
    if " " in value or "\t" in value:
        return f'"{value}"'
    return value


def format_dotenv(env_vars: Mapping[str, str]) -> str:
    """Serialize an environment mapping to dotenv format."""
    if not env_vars:
        return ""
    lines = [f"{key}={_quote_value(value)}" for key, value in env_vars.items()]
    return "\n".join(lines) + "\n"


def write_env_file(env_vars: Mapping[str, str], path: str | Path) -> Path:
    """Write an environment mapping to a .env file, creating parent directories if needed."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(format_dotenv(env_vars), encoding="utf-8")
    return target
